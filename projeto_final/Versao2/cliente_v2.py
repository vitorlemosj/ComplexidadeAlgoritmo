import os
import threading
import random
import json
import base64
import requests
import rsa


# Carrega a chave pública RSA gerada por gerar_chaves.py
with open('publica.pem', mode='rb') as f:
    CHAVE_PUBLICA = rsa.PublicKey.load_pkcs1(f.read())


# Classe que representa uma impressora 3D com sensor de vibração
class Impressora3D:
    def __init__(self, id_impressora):
        self.id = id_impressora
        self.leituras = []           # Todas as leituras brutas
        self.leituras_filtradas = [] # Apenas leituras após limiar (Otimização 1)


# ==========================================================
# (d.1 + OTIMIZAÇÃO 1) GERAÇÃO COM LIMIAR POR THREAD
# Complexidade: O(M)
# Justificativa: Um único laço de M iterações por thread. A cada
#   iteração, uma comparação de limiar decide se a leitura é
#   relevante. Todas as operações internas são O(1).
# Consequências: O limiar reduz o volume de dados transmitidos
#   (leituras_filtradas << leituras), aliviando o servidor sem
#   custo adicional de CPU no cliente — a filtragem é feita "de
#   graça" durante a geração.
# ==========================================================
def _gerar_leituras_com_limiar(impressora, num_leituras):
    ultimo_valor = 0.0
    for _ in range(num_leituras):
        # Truncamento manual — sem round()
        valor = random.uniform(0.1, 5.0)
        valor_truncado = int(valor * 100) / 100.0
        impressora.leituras.append(valor_truncado)

        # Otimização 1: Controle por limiar — só acumula se a diferença
        # em relação à última leitura enviada for >= 0.5
        diferenca = valor_truncado - ultimo_valor
        # Valor absoluto manual — sem abs()
        if diferenca < 0:
            diferenca = -diferenca
        if diferenca >= 0.5:
            impressora.leituras_filtradas.append(valor_truncado)
            ultimo_valor = valor_truncado


# ==========================================================
# (d.1) PARALELIZAÇÃO — UMA THREAD POR IMPRESSORA
# Complexidade: O(N * M) — trabalho total; O(M) — tempo de parede
# Justificativa: N threads, cada uma executando O(M). O join()
#   aguarda todas. O trabalho total é N * M, mas o tempo real é
#   O(M) graças à execução paralela.
# Consequências: Simula adequadamente N dispositivos remotos
#   sensoriando e filtrando dados de forma independente e simultânea.
# ==========================================================
def disparar_threads(impressoras, num_leituras):
    threads = []
    for impressora in impressoras:
        t = threading.Thread(
            target=_gerar_leituras_com_limiar,
            args=(impressora, num_leituras)
        )
        threads.append(t)
        t.start()

    for t in threads:
        t.join()


# ==========================================================
# (OTIMIZAÇÃO 3) COMPARAÇÃO PAR-A-PAR DESLOCADA PARA O CLIENTE
# Complexidade: O(N * M + N^2)
# Justificativa: Etapa 1 — pré-cálculo de médias percorre N
#   impressoras com M leituras cada → O(N * M). Etapa 2 —
#   comparação par-a-par visita cada par (i, j) com j > i → O(N^2).
# Consequências: Ao executar esta função no cliente em vez do
#   servidor, o custo O(N^2) é distribuído entre os N clientes,
#   eliminando o gargalo central que afetava o servidor na V1.
#   O servidor V2 nunca executa esta operação.
# ==========================================================
def comparar_vibracoes_local(impressoras):
    print("\n[ OTIMIZAÇÃO 3: COMPARAÇÃO O(N^2) EXECUTADA NO CLIENTE ]")
    n = len(impressoras)

    # Etapa 1: Pré-cálculo das médias — O(N * M)
    medias = []
    for imp in impressoras:
        leituras = imp.leituras_filtradas if imp.leituras_filtradas else imp.leituras
        soma = 0
        for v in leituras:
            soma += v
        # Divisão manual — sem sum() ou statistics.mean()
        media = soma / len(leituras) if len(leituras) > 0 else 0
        medias.append(media)

    # Etapa 2: Comparação par-a-par — O(N^2)
    for i in range(n):
        for j in range(i + 1, n):
            diferenca = medias[i] - medias[j]
            # Valor absoluto manual — sem abs()
            if diferenca < 0:
                diferenca = -diferenca
            # Truncamento manual — sem round()
            dif_truncada = int(diferenca * 100) / 100.0
            print(f"  Imp. {impressoras[i].id:2} vs Imp. {impressoras[j].id:2}"
                  f" -> Dif. média: {dif_truncada:.2f}")


# ==========================================================
# (d.3) ENCRIPTAÇÃO COM ALEATORIEDADE REAL (os.urandom)
# Complexidade: O(K) onde K = tamanho do payload em bytes
# Justificativa: A encriptação RSA processa o payload byte a byte.
#   O tamanho do payload depende do número de leituras filtradas,
#   que é no máximo M. A geração do nonce é O(1) — chamada única
#   ao kernel.
# Consequências: A encriptação garante intratabilidade — um atacante
#   que intercepte o pacote não consegue decifrá-lo sem a chave
#   privada. O nonce gerado por os.urandom() garante que dois
#   payloads idênticos produzam cifras diferentes, impedindo ataques
#   de repetição.
# ==========================================================
def encriptar_payload(impressora):
    # Aleatoriedade real: os.urandom() lê entropia do kernel do SO
    # via eventos físicos de hardware (timing de interrupções, I/O).
    # É criptograficamente seguro e imprevisível — diferente de random.
    nonce = os.urandom(16)
    nonce_hex = nonce.hex()

    # Monta o payload com o nonce de aleatoriedade real visível
    leituras = impressora.leituras_filtradas if impressora.leituras_filtradas else impressora.leituras
    payload = {
        "id": impressora.id,
        "leituras": leituras,
        "nonce_urandom": nonce_hex  # Garante unicidade e imprevisibilidade do pacote
    }

    json_bytes = json.dumps(payload).encode('utf-8')

    print(f"\n  [PAYLOAD ORIGINAL   ] Imp. {impressora.id}: {payload}")

    # Encriptação RSA com a chave pública
    cifrado = rsa.encrypt(json_bytes, CHAVE_PUBLICA)
    base64_str = base64.b64encode(cifrado).decode('utf-8')

    print(f"  [PAYLOAD ENCRIPTADO ] Imp. {impressora.id}: {base64_str[:50]}... (truncado)")

    return base64_str


# ==========================================================
# MAIN
# ==========================================================
def main():
    N = 10  # Número de impressoras monitoradas
    M = 8   # Leituras por impressora (mais leituras para o limiar ter efeito)

    impressoras = [Impressora3D(i + 1) for i in range(N)]

    print("[ CLIENTE V2 — COM OTIMIZAÇÕES + ENCRIPTAÇÃO ]")
    print(f"Disparando {N} threads com filtragem por limiar...\n")

    # (d.1) Uma thread por impressora, com filtragem por limiar embutida
    disparar_threads(impressoras, M)

    # Exibe resumo da Otimização 1
    print("[ OTIMIZAÇÃO 1: CONTROLE POR LIMIAR ]")
    for imp in impressoras:
        print(f"  Imp. {imp.id:2}: {len(imp.leituras)} leituras brutas"
              f" -> {len(imp.leituras_filtradas)} enviadas"
              f" (filtradas: {len(imp.leituras) - len(imp.leituras_filtradas)})")

    # (Otimização 3) Executa a operação pesada localmente
    comparar_vibracoes_local(impressoras)

    # (d.3) Encripta e envia cada impressora individualmente
    print("\n[ INICIANDO TRANSMISSÃO SEGURA PARA O SERVIDOR V2 ]")
    url = "http://127.0.0.1:5001/api/v2/leitura"

    for imp in impressoras:
        leituras = imp.leituras_filtradas if imp.leituras_filtradas else imp.leituras
        if not leituras:
            continue

        base64_cifrado = encriptar_payload(imp)

        try:
            requests.post(url, json={"dados_encriptados": base64_cifrado})
        except Exception as e:
            print(f"  [ERRO] Impressora {imp.id}: {e}")

    print("\n[ CLIENTE V2 ] Transmissão concluída.")


if __name__ == "__main__":
    main()
