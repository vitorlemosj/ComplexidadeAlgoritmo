from flask import Flask, request, jsonify

app = Flask(__name__)

# Estrutura de acumulação em memória — sem bibliotecas de persistência
# Dicionário: id_impressora -> lista de leituras acumuladas
banco_de_dados = {}


# ==========================================================
# IMPRIMIR LEITURAS
# Complexidade: O(N * M)
# Justificativa: Um laço externo percorre as N impressoras e um laço
#   interno percorre as M leituras de cada uma para montar a linha de
#   saída. Todas as operações internas têm custo constante O(1).
# Consequências: O crescimento é proporcional ao volume total de
#   dados recebidos (N * M). Para volumes grandes, a impressão pode
#   se tornar um gargalo de I/O, mas não de CPU.
# ==========================================================
def imprimir_leituras(banco):
    print("\n[ LEITURAS RECEBIDAS ]")
    print("ID  | VALORES")
    print("----+--------------------------------------------------")
    for id_imp in banco:
        linha = ""
        for v in banco[id_imp]:
            linha += f"{v:.2f}  "
        print(f"{id_imp:2}  | {linha}")


# ==========================================================
# ORDENAÇÃO — BUBBLE SORT
# Complexidade: O(N * M^2)
# Justificativa: Para cada uma das N impressoras, aplica-se o Bubble
#   Sort nas M leituras. O Bubble Sort possui dois laços aninhados
#   dependentes de M, resultando em até M^2 comparações no pior caso.
#   Multiplicado por N impressoras, o custo total é N * M^2.
# Consequências: Executar esta operação no servidor é custoso. Com
#   M grande (ex: 1000 leituras), o tempo quadrático pode bloquear o
#   servidor para novos clientes durante a ordenação. Esta é a
#   ineficiência central que a Versão 2 resolve deslocando ou
#   eliminando esta operação.
# ==========================================================
def ordenar_leituras(banco):
    for id_imp in banco:
        leituras = banco[id_imp]
        n = len(leituras)
        for i in range(n):
            for j in range(0, n - i - 1):
                # Ordenação crescente — sem usar sort() ou sorted()
                if leituras[j] > leituras[j + 1]:
                    temp = leituras[j]
                    leituras[j] = leituras[j + 1]
                    leituras[j + 1] = temp


# ==========================================================
# COMPARAÇÃO PAR-A-PAR — OPERAÇÃO PESADA NO SERVIDOR (V1)
# Complexidade: O(N * M + N^2)
# Justificativa: Etapa 1 — pré-cálculo das médias: um laço percorre
#   as N impressoras e, para cada uma, acumula as M leituras em um
#   laço interno → O(N * M). Etapa 2 — comparação par-a-par: dois
#   laços aninhados visitam cada par único (i, j) com j > i → O(N^2).
#   O custo total é O(N * M + N^2), dominado por O(N^2) quando N é
#   grande e M é pequeno.
# Consequências: É a função mais pesada do servidor na Versão 1.
#   Rodando no servidor, ela consome recursos que poderiam atender
#   outros clientes. Com N = 1000 impressoras, são ~500.000
#   comparações apenas na segunda etapa. Este é o principal problema
#   de complexidade resolvido pelo deslocamento para o cliente na V2.
# ==========================================================
def comparar_vibracoes(banco):
    print("\n[ COMPARAÇÃO PAR-A-PAR — EXECUTADA NO SERVIDOR V1 ]")
    ids = list(banco.keys())
    n = len(ids)

    # Etapa 1: Pré-cálculo das médias — O(N * M)
    medias = []
    for id_imp in ids:
        soma = 0
        for v in banco[id_imp]:
            soma += v
        # Divisão manual — sem usar statistics.mean() ou sum()
        media = soma / len(banco[id_imp]) if len(banco[id_imp]) > 0 else 0
        medias.append(media)

    # Etapa 2: Comparação par-a-par — O(N^2)
    for i in range(n):
        for j in range(i + 1, n):
            diferenca = medias[i] - medias[j]
            # Valor absoluto manual — sem usar abs()
            if diferenca < 0:
                diferenca = -diferenca
            # Truncamento manual para 2 casas — sem usar round()
            dif_truncada = int(diferenca * 100) / 100.0
            print(f"  Imp. {ids[i]:2} vs Imp. {ids[j]:2} -> Dif. média: {dif_truncada:.2f}")


# ==========================================================
# ROTA — RECEBER LEITURA DE UMA IMPRESSORA
# Complexidade da rota: O(M) por requisição — acumulação simples.
# O custo O(N * M^2 + N^2) ocorre após todas as leituras chegarem,
# ao disparar ordenar_leituras() e comparar_vibracoes().
# ==========================================================
@app.route('/api/v1/leitura', methods=['POST'])
def receber_leitura():
    dados = request.json
    id_imp = dados['id']
    leituras = dados['leituras']

    # Acumula as leituras no banco em memória
    if id_imp not in banco_de_dados:
        banco_de_dados[id_imp] = []
    for v in leituras:
        banco_de_dados[id_imp].append(v)

    print(f"[SERVIDOR V1] Leituras recebidas da Impressora {id_imp}: {leituras}")

    # Após receber dados das 10 impressoras, executa os processamentos pesados
    if len(banco_de_dados) == 10:
        print("\n[ SERVIDOR V1 — PROCESSAMENTO COMPLETO ]")
        imprimir_leituras(banco_de_dados)

        print("\n[ Ordenando com Bubble Sort... ]")
        ordenar_leituras(banco_de_dados)
        imprimir_leituras(banco_de_dados)

        comparar_vibracoes(banco_de_dados)

    return jsonify({"status": "sucesso", "mensagem": "leitura recebida"}), 200


# ==========================================================
# MAIN
# ==========================================================
if __name__ == "__main__":
    print("[ SERVIDOR V1 ] Rodando na porta 5000 — sem otimizações...")
    app.run(port=5000, debug=False)
