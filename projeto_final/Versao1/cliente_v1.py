import threading
import random
import requests


# Classe que representa uma impressora 3D com sensor de vibração
class Impressora3D:
    def __init__(self, id_impressora):
        self.id = id_impressora
        self.leituras = []


# ==========================================================
# (d.1) GERAÇÃO E ENVIO DE LEITURAS POR THREAD
# Complexidade: O(M)
# Justificativa: Cada thread executa um único laço de M iterações
#   para gerar as leituras da impressora que lhe foi atribuída.
#   Todas as operações internas (geração, truncamento, append)
#   têm custo constante O(1).
# Consequências: Cada thread escala linearmente com M. Como as N
#   threads rodam em paralelo, o tempo de parede é O(M), mas o
#   trabalho total do sistema é O(N * M).
# ==========================================================
def _gerar_e_enviar(impressora, num_leituras, url):
    for _ in range(num_leituras):
        # Truncamento manual para 2 casas decimais — sem usar round()
        valor = random.uniform(0.1, 5.0)
        valor_truncado = int(valor * 100) / 100.0
        impressora.leituras.append(valor_truncado)

    # Monta o payload desta impressora e envia ao servidor
    payload = {"id": impressora.id, "leituras": impressora.leituras}
    try:
        requests.post(url, json=payload)
        print(f"[CLIENTE V1] Impressora {impressora.id:2} -> dados enviados: {impressora.leituras}")
    except Exception as e:
        print(f"[CLIENTE V1] Erro ao enviar Impressora {impressora.id}: {e}")


# ==========================================================
# (d.1) PARALELIZAÇÃO — UMA THREAD POR IMPRESSORA
# Complexidade: O(N * M)
# Justificativa: São criadas N threads, uma por impressora. Cada
#   thread executa _gerar_e_enviar em O(M). O join() aguarda todas
#   concluírem. O trabalho total realizado é N * M operações.
# Consequências: O uso de threads reduz o tempo de parede para
#   aproximadamente O(M), mas a complexidade de trabalho total
#   permanece O(N * M) — proporcional ao volume de dados gerados.
# ==========================================================
def disparar_threads(impressoras, num_leituras, url):
    threads = []
    for impressora in impressoras:
        t = threading.Thread(
            target=_gerar_e_enviar,
            args=(impressora, num_leituras, url)
        )
        threads.append(t)
        t.start()

    for t in threads:
        t.join()


# ==========================================================
# MAIN
# ==========================================================
def main():
    N = 10  # Número de impressoras monitoradas
    M = 5   # Leituras por impressora

    impressoras = [Impressora3D(i + 1) for i in range(N)]

    url = "http://127.0.0.1:5000/api/v1/leitura"

    print("[ CLIENTE V1 — SEM OTIMIZAÇÕES ]")
    print(f"Disparando {N} threads (uma por impressora)...\n")

    # (d.1) Uma thread por impressora — cada thread gera e envia seus dados
    disparar_threads(impressoras, M, url)

    print("\n[ CLIENTE V1 ] Todas as leituras enviadas ao servidor.")


if __name__ == "__main__":
    main()
