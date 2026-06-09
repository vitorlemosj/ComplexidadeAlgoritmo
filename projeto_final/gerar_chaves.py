import os
import rsa

# ==========================================================
# GERADOR DE CHAVES RSA COM ALEATORIEDADE REAL
#
# Fonte de aleatoriedade real: os.urandom()
# Justificativa: os.urandom() lê entropia do kernel do sistema
#   operacional, coletada de eventos físicos imprevisíveis do
#   hardware (timing de interrupções, movimentos de disco, rede,
#   etc.). Diferente do módulo 'random' (Mersenne Twister), que é
#   determinístico e reproduzível dado o mesmo seed, o os.urandom()
#   é criptograficamente seguro e não pode ser reproduzido por um
#   atacante, mesmo que ele conheça o código-fonte.
#
# A biblioteca 'rsa' utiliza os.urandom() internamente ao gerar o
# par de chaves. Aqui tornamos essa chamada explícita e visível,
# capturando e exibindo a entropia antes da geração, para fins de
# demonstração acadêmica.
# ==========================================================


def gerar_chaves():
    # --- Captura explícita da aleatoriedade real ---
    # Complexidade: O(1)
    # Justificativa: os.urandom(32) é uma única chamada ao kernel,
    #   independente de N ou M. Custo constante.
    # Consequências: Nenhuma — é a operação mais leve do programa.
    entropia_real = os.urandom(32)
    print("[ FONTE DE ALEATORIEDADE REAL: os.urandom() ]")
    print(f"  Entropia capturada (32 bytes): {entropia_real.hex()}")
    print("  Origem: kernel do SO via eventos físicos de hardware\n")

    # --- Geração do par de chaves RSA 2048 bits ---
    # Complexidade: O(1) em relação a N e M do mini-mundo.
    # Justificativa: A geração de chaves é uma operação isolada,
    #   executada uma única vez, independente dos dados monitorados.
    # Consequências: Chaves maiores (ex: 4096 bits) aumentam o custo
    #   da geração e da encriptação/decriptação, mas aumentam a
    #   intratabilidade para o atacante.
    print("Gerando par de chaves RSA 2048 bits...")
    chave_publica, chave_privada = rsa.newkeys(2048)

    with open('Versao2/publica.pem', 'wb') as arquivo:
        arquivo.write(chave_publica.save_pkcs1())

    with open('Versao2/privada.pem', 'wb') as arquivo:
        arquivo.write(chave_privada.save_pkcs1())

    print("Chaves salvas em 'Versao2/publica.pem' e 'Versao2/privada.pem'.")
    print("\nATENÇÃO: Execute este script apenas uma vez antes de rodar a Versao2.")


if __name__ == "__main__":
    gerar_chaves()
