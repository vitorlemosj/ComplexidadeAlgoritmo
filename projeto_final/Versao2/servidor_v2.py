import rsa
import base64
import json
from flask import Flask, request, jsonify

app = Flask(__name__)

# Carrega a chave privada RSA gerada por gerar_chaves.py
with open('privada.pem', mode='rb') as f:
    CHAVE_PRIVADA = rsa.PrivateKey.load_pkcs1(f.read())


# ==========================================================
# (OTIMIZAÇÃO 2) FILA MANUAL COM TAMANHO MÁXIMO
# Complexidade de enfileiramento: O(L) onde L = limite da fila
# Justificativa: Ao atingir o limite, o método enfileirar()
#   reconstrói a lista copiando apenas os itens a partir do índice 1,
#   descartando o mais antigo (FIFO). Este laço percorre no máximo
#   L - 1 elementos, onde L é o limite fixo da fila.
# Consequências: Como L é uma constante definida em tempo de projeto
#   (não cresce com N nem com M), o custo efetivo é O(1). O servidor
#   nunca acumula mais do que L leituras por impressora, mantendo
#   o consumo de memória bounded independentemente do volume de dados
#   recebidos — este é o ganho central da Otimização 2.
# ==========================================================
class FilaManual:
    def __init__(self, limite):
        self.limite = limite
        self.itens = []

    def enfileirar(self, item):
        # Se a fila atingiu o limite, descarta o mais antigo (FIFO)
        # O laço de cópia é O(L), mas L é constante → efetivamente O(1)
        if len(self.itens) >= self.limite:
            nova_lista = []
            for i in range(1, len(self.itens)):
                nova_lista.append(self.itens[i])
            self.itens = nova_lista  # sem pop(0) — que seria O(N) em lista Python
        self.itens.append(item)

    def listar(self):
        resultado = []
        for v in self.itens:
            resultado.append(v)
        return resultado


# Banco de dados em memória: uma fila por impressora
# Inicialização: O(N) — N = 10 impressoras conhecidas
banco_de_dados = {}
for _i in range(1, 11):
    banco_de_dados[_i] = FilaManual(limite=3)


# ==========================================================
# (d.3) DECRIPTAÇÃO RSA COM CHAVE PRIVADA
# Complexidade: O(K) onde K = tamanho do payload cifrado em bytes
# Justificativa: A decriptação RSA processa o bloco cifrado de K
#   bytes. K é determinado pelo tamanho do payload enviado pelo
#   cliente, que por sua vez depende do número de leituras filtradas.
# Consequências: O servidor não executa nenhuma operação de
#   complexidade O(N^2) ou O(N * M^2). Todo o peso computacional
#   foi deslocado para o cliente (Otimização 3) ou eliminado
#   (Otimização 1 e 2). Isso mantém o servidor responsivo mesmo
#   com muitos clientes simultâneos.
# ==========================================================
def decriptar_payload(base64_str):
    # Decodifica Base64 → bytes cifrados
    cifrado = base64.b64decode(base64_str)
    # Decripta com a chave privada RSA
    decifrado = rsa.decrypt(cifrado, CHAVE_PRIVADA).decode('utf-8')
    return json.loads(decifrado)


# ==========================================================
# ROTA — RECEBER E PROCESSAR LEITURA ENCRIPTADA
# Complexidade por requisição: O(L) amortizado
#   (decriptação O(K) + enfileiramento O(L) com L constante)
# Justificativa: Cada requisição decripta um bloco de tamanho fixo
#   (limitado pelo RSA 2048) e enfileira no máximo M leituras em
#   uma fila de tamanho L fixo. Nenhuma operação de complexidade
#   variável com N é executada aqui.
# Consequências: O servidor V2 mantém custo constante por
#   requisição, independente de quantas impressoras existam ou
#   quantas leituras cada uma envie.
# ==========================================================
@app.route('/api/v2/leitura', methods=['POST'])
def receber_leitura_encriptada():
    try:
        base64_cifrado = request.json.get('dados_encriptados')

        print(f"\n[SERVIDOR V2] Dado encriptado recebido: {base64_cifrado[:50]}...")

        # Decripta e desserializa
        payload = decriptar_payload(base64_cifrado)

        id_imp = payload['id']
        leituras = payload['leituras']
        nonce = payload['nonce_urandom']

        print(f"[SERVIDOR V2] Payload decriptado:")
        print(f"  -> Impressora : {id_imp}")
        print(f"  -> Leituras   : {leituras}")
        print(f"  -> Nonce real : {nonce}  (gerado via os.urandom no cliente)")

        # Otimização 2: armazena apenas as últimas 'limite' leituras
        for v in leituras:
            banco_de_dados[id_imp].enfileirar(v)

        fila_atual = banco_de_dados[id_imp].listar()
        print(f"  -> Fila (max 3): {fila_atual}")

        return jsonify({"status": "sucesso"}), 200

    except Exception as e:
        print(f"[SERVIDOR V2] Falha na decriptação: {e}")
        return jsonify({"status": "erro", "detalhe": str(e)}), 500


# ==========================================================
# MAIN
# ==========================================================
if __name__ == "__main__":
    print("[ SERVIDOR V2 ] Rodando na porta 5001 — com otimizações + RSA...")
    app.run(port=5001, debug=False)
