import random
import threading


# Classe que representa uma impressora 3D com sensor de vibração
class Impressora3D:
    def __init__(self, id_impressora):
        self.id = id_impressora
        self.leituras = []


# (a) GERAÇÃO DE DADOS — COM THREADS
# Complexidade: O(N * M)
# Justificativa: São criadas N threads, uma por impressora. Cada thread
#   executa um laço de M iterações para gerar as leituras. Considerando
#   execução paralela, o tempo de parede é O(M) — mas a complexidade
#   total de trabalho realizado pelo sistema continua sendo O(N * M),
#   pois N * M operações de escrita são executadas no total.
# Consequências: O uso de threads reduz o tempo de execução real para
#   entradas grandes, pois as gerações ocorrem em paralelo. Ainda assim,
#   a complexidade de trabalho cresce proporcionalmente ao produto N * M.

def _gerar_leituras_impressora(impressora, num_leituras):
    """Função executada por cada thread: gera M leituras para uma impressora."""
    for _ in range(num_leituras):
        # Geração randômica e truncamento manual para 2 casas decimais sem usar round()
        valor = random.uniform(0.1, 5.0)
        valor_truncado = int(valor * 100) / 100.0
        impressora.leituras.append(valor_truncado)


def gerar_dados(impressoras, num_leituras):
    """Cria uma thread por impressora e aguarda todas concluírem."""
    threads = []
    for impressora in impressoras:
        t = threading.Thread(
            target=_gerar_leituras_impressora,
            args=(impressora, num_leituras)
        )
        threads.append(t)
        t.start()

    # Aguarda todas as threads terminarem antes de prosseguir
    for t in threads:
        t.join()


# (d.1) IMPRIMIR LISTA DE IMPRESSORAS
# Complexidade: O(N)
# Justificativa: Existe apenas um laço de repetição que percorre a lista
#   de N impressoras uma única vez, executando uma operação de impressão
#   de custo constante a cada iteração.
# Consequências: Escala perfeitamente. Mesmo com milhares de impressoras,
#   a execução permanece extremamente rápida e linear.

def imprimir_impressoras(impressoras):
    print("\n[ LISTA DE IMPRESSORAS MONITORADAS ]")
    print("COLUNA DE IDENTIFICAÇÃO")
    print("-----------------------")
    for impressora in impressoras:
        print(f"IMPRESSORA-{impressora.id}")


# (d.2) IMPRIMIR LEITURAS POR IMPRESSORA
# Complexidade: O(N * M)
# Justificativa: Um laço externo percorre as N impressoras e um laço
#   interno percorre as M leituras de cada impressora para montar a
#   linha de saída. Todas as operações internas têm custo constante.
# Consequências: O crescimento do tempo de execução é diretamente
#   proporcional ao volume total de dados gerados no sistema (N * M).

def imprimir_leituras(impressoras):
    print("\n[ LEITURAS DE VIBRAÇÃO ]")
    print("ID  | VALORES LIDOS DOS SENSORES")
    print("----+-------------------------------------------------")
    for impressora in impressoras:
        linha_leituras = ""
        for leitura in impressora.leituras:
            # :.2f garante exibição uniforme com exatamente 2 casas decimais
            linha_leituras += f"{leitura:.2f}  "
        print(f"{impressora.id:2}  | {linha_leituras}")


# (d.3) ORDENAÇÃO (BUBBLE SORT)
# Complexidade: O(N * M^2)
# Justificativa: Para cada uma das N impressoras, aplicamos o Bubble Sort
#   sobre suas M leituras. O Bubble Sort possui dois laços aninhados
#   dependentes de M, resultando em até M^2 comparações no pior caso
#   (lista invertida). O laço externo (N impressoras) multiplica esse
#   custo, totalizando N * M^2.
# Consequências: Ineficiente quando M é muito grande. O tempo de
#   ordenação cresce de forma quadrática em relação a M. Para valores
#   pequenos de M (como o M=5 deste sistema) o impacto é desprezível,
#   mas em cenários com centenas de leituras por impressora o desempenho
#   se tornaria inaceitável.

def ordenar_leituras(impressoras):
    for impressora in impressoras:
        n = len(impressora.leituras)
        for i in range(n):
            for j in range(0, n - i - 1):
                # Ordenação crescente implementada manualmente (sem sort())
                if impressora.leituras[j] > impressora.leituras[j + 1]:
                    temp = impressora.leituras[j]
                    impressora.leituras[j] = impressora.leituras[j + 1]
                    impressora.leituras[j + 1] = temp



# (d.4) FUNCIONALIDADE EXTRA — COMPARAÇÃO DE VIBRAÇÃO MÉDIA
# Complexidade: O(N * M + N^2) ≡ O(N^2) para N >> M, ou O(N * M)
#   dominante quando M >> N. No geral, a complexidade é O(N * M + N^2).
#
# Justificativa: O algoritmo é dividido em duas etapas:
#   1) Pré-cálculo das médias: um único laço percorre as N impressoras
#      e, dentro dele, um laço percorre as M leituras para somar os
#      valores → custo O(N * M).
#   2) Comparação par-a-par: dois laços aninhados percorrem todos os
#      pares únicos de impressoras (i, j) com j > i → custo O(N^2).
#   O custo total é O(N * M + N^2), satisfazendo o requisito de
#   complexidade igual ou superior a O(N^2).
#
# Consequências: É a função mais pesada do programa. O crescimento
#   quadrático em N, combinado com o custo linear em M para o pré-
#   cálculo, torna esta função crítica quando o número de impressoras
#   monitoradas cresce muito. Com N = 1000 impressoras, seriam
#   realizadas ~500.000 comparações apenas na etapa par-a-par.

def comparar_vibracoes(impressoras):
    print("\n[ COMPARAÇÃO DE VIBRAÇÃO MÉDIA ENTRE PARES DE IMPRESSORAS ]\n")

    n_impressoras = len(impressoras)

    # --- Etapa 1: Pré-cálculo das médias — O(N * M) ---
    # Cada média é calculada percorrendo as M leituras de cada impressora.
    # O resultado é armazenado em uma lista indexada para reutilização.
    medias = []
    for impressora in impressoras:
        soma = 0
        for v in impressora.leituras:
            soma += v
        # Divisão manual — sem usar statistics.mean() ou similar
        media = soma / len(impressora.leituras)
        medias.append(media)

    # --- Etapa 2: Comparação par-a-par — O(N^2) ---
    # Cada par único (i, j) é visitado exatamente uma vez (j > i),
    # evitando comparações duplicadas e auto-comparações.
    for i in range(n_impressoras):
        for j in range(i + 1, n_impressoras):
            # Cálculo de diferença absoluta manual (sem usar abs() nativo)
            diferenca = medias[i] - medias[j]
            if diferenca < 0:
                diferenca = -diferenca

            # Truncamento manual para 2 casas (sem usar round() nativo)
            dif_truncada = int(diferenca * 100) / 100.0

            print(
                f"Imp. {impressoras[i].id:2} vs Imp. {impressoras[j].id:2}"
                f" -> Diferença da média: {dif_truncada:.2f}"
            )


# MAIN

def main():
    N = 10  # Quantidade de impressoras monitoradas
    M = 5   # Quantidade de leituras geradas por impressora

    impressoras = []

    # Criar as N impressoras
    for i in range(N):
        impressoras.append(Impressora3D(i + 1))

    # (a) Gerar dados automaticamente com threads (uma thread por impressora)
    gerar_dados(impressoras, M)

    # (d.1) Imprimir lista com coluna de identificação
    imprimir_impressoras(impressoras)

    # (d.2) Imprimir leituras por impressora (antes da ordenação)
    imprimir_leituras(impressoras)

    print("\n[ Processando: Ordenando leituras com Bubble Sort... ]")

    # (d.3) Ordenação crescente das leituras
    ordenar_leituras(impressoras)

    # Imprimir leituras já ordenadas para validação
    imprimir_leituras(impressoras)

    # (d.4) Funcionalidade extra — comparação par-a-par das médias
    comparar_vibracoes(impressoras)


# Execução
if __name__ == "__main__":
    main()