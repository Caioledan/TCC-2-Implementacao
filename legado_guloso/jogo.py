"""Partida do jogo de coloracao GULOSA (humano x minimax).

Parte do pacote `legado_guloso` -- veja o aviso no topo de `minimax.py`: isto
NAO e o Jogo de Coloracao Harmonica do TCC. Para o jogo do TCC use
`../jogar.py`.

Uso:
    python jogo.py                 # instancia pequena, voce joga de Alice
    python jogo.py --jogador Bob
    python jogo.py --k 4 --grafico

Correcoes em relacao a versao original, marcadas com "[corrigido]".
"""

import argparse
import sys

import networkx as nx

# [corrigido] nada disso estava importado: `jogadas`, `minimax`,
# `colorir_vertice`, `grafo_colorido`, `vertice_nao_colorivel` e
# `pegar_vertices_nao_coloridos` vinham de minimax.py, e `mostrar_grafo`
# simplesmente nao existia em lugar nenhum.
from minimax import (colorir_vertice, grafo_colorido, jogadas, minimax,
                     pegar_vertices_nao_coloridos, vertice_nao_colorivel)
from reducao import cnf_pequena, reducao


def mostrar_grafo(G, phi=None, titulo="", grafico=False):
    """[corrigido] funcao chamada pelo codigo original mas nunca definida.

    Por padrao imprime no terminal; com grafico=True abre uma janela do
    matplotlib.
    """
    estado = ", ".join(f"{v}={G.nodes[v]['color']}" for v in sorted(G.nodes))
    print(f"  {estado}")
    if not grafico:
        return
    import matplotlib.pyplot as plt
    pos = nx.spring_layout(G, seed=42)
    nx.draw(G, pos, with_labels=True, font_size=7, node_size=700,
            node_color=[G.nodes[v]["color"] for v in G.nodes],
            edgecolors="black")
    plt.title(titulo)
    plt.tight_layout()
    plt.show()


def escolher_lado():
    """[corrigido] o original fazia `jogadas[input(...)]`, que quebra com
    KeyError a qualquer erro de digitacao e nao aceitava minusculas."""
    while True:
        resposta = input("Escolha um jogador (Alice ou Bob): ").strip().lower()
        if resposta in ("alice", "bob"):
            return resposta.capitalize()
        print("  resposta invalida; digite Alice ou Bob")


def jogo_coloracao_gulosa(G, phi, jogador_humano, k=3, grafico=False):
    """[corrigido] a assinatura original recebia `jogador` mas nunca era
    chamada de lugar nenhum, e `k = 3` convivia com um `minimax(G_copia, 3,
    ...)` com o 3 escrito na mao. Agora `k` e um parametro unico."""
    jogador = jogadas["Alice"]          # Alice sempre comeca
    jogo = 0
    num_turnos = 1
    vertice_travado = None

    while jogo == 0:
        vertices_nao_coloridos = pegar_vertices_nao_coloridos(G)
        print(f"Turno: {num_turnos}")
        nome = "Alice" if jogador == jogadas["Alice"] else "Bob"

        if jogador_humano == nome:
            print(f"  vertices disponiveis: {vertices_nao_coloridos}")
            vertice = input(f"  {nome} - digite o vertice: ").strip()
            if vertice not in vertices_nao_coloridos:
                print("  Vertice ja esta colorido ou nao existe")
                continue
            colorir_vertice(G, vertice)
            print(f"  {nome} colore {vertice} de "
                  f"{G.nodes[vertice]['color']}")
        else:
            G_copia = G.copy()
            res = minimax(G_copia, k, jogador)
            alice_vence = res[0]
            # Alice quer alice_vence=True; Bob quer False.
            tem_jogada_vencedora = alice_vence if nome == "Alice" else not alice_vence
            if not tem_jogada_vencedora or res[2] is None:
                # [corrigido] o original indexava [0] sem checar se a lista
                # estava vazia.
                if not vertices_nao_coloridos:
                    break
                vertice = vertices_nao_coloridos[0]
                colorir_vertice(G, vertice)
                print(f"  {nome} perde: {res[1]} - Vertice: {vertice} - "
                      f"Cor: {G.nodes[vertice]['color']}")
            else:
                vertice = res[2]
                colorir_vertice(G, vertice)
                print(f"  {nome} vence: {res[1]} - Vertice: {vertice} - "
                      f"Cor: {G.nodes[vertice]['color']}")

        jogador = (jogadas["Bob"] if jogador == jogadas["Alice"]
                   else jogadas["Alice"])

        if grafo_colorido(G, k):
            jogo = 1
        travado, vertice_travado = vertice_nao_colorivel(G, k)
        if travado:
            jogo = -1
        num_turnos += 1
        mostrar_grafo(G, phi, titulo=f"Turno {num_turnos - 1}", grafico=grafico)

    if jogo == 1:
        print("\nJogo terminou com Alice vencendo")
    else:
        print(f"\nJogo terminou com Bob vencendo - "
              f"Vertice nao colorivel: {vertice_travado}")
    return jogo


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Jogo de coloracao gulosa sobre o grafo da reducao "
                    "POS-CNF (codigo legado, nao e o JCH do TCC).")
    p.add_argument("--k", type=int, default=3, help="numero de cores")
    p.add_argument("--jogador", choices=["Alice", "Bob", "nenhum"],
                   default=None, help="lado controlado por voce")
    p.add_argument("--grafico", action="store_true",
                   help="desenha o grafo a cada turno com matplotlib")
    args = p.parse_args(argv)

    phi = cnf_pequena
    G = reducao(phi)
    print(f"Grafo da reducao: {G.number_of_nodes()} vertices, "
          f"{G.number_of_edges()} arestas, k = {args.k}\n")

    jogador_humano = args.jogador if args.jogador else escolher_lado()
    jogo_coloracao_gulosa(G, phi, jogador_humano, k=args.k,
                          grafico=args.grafico)
    return 0


if __name__ == "__main__":
    sys.exit(main())
