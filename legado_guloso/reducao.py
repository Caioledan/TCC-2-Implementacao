"""Reducao de uma formula POS-CNF para o grafo do jogo de coloracao gulosa.

Parte do pacote `legado_guloso` -- veja o aviso no topo de `minimax.py`: isto
NAO e o Jogo de Coloracao Harmonica do TCC.

Correcoes em relacao a versao original, marcadas com "[corrigido]".
"""

import networkx as nx                         # [corrigido] faltava o import

from minimax import colors                    # [corrigido] `colors` vinha de
#                                               minimax.py e nao era importado


def reducao(formula):
    G = nx.Graph()
    G.add_node('V')
    count_clausula = 1
    for clausula in formula["clausulas"]:
        G.add_node(f"C{count_clausula}")            # C1, C2, C3, ...
        G.add_edge('V', f"C{count_clausula}")       # V - C1, V - C2, ...
        # [corrigido] a chamada original era `criar_ciclo_clausula`
        # (singular), mas a funcao se chama `criar_ciclos_clausula`.
        criar_ciclos_clausula(G, clausula, count_clausula)
        count_clausula += 1
    criar_vertices_variavel(formula, G)
    nx.set_node_attributes(G, colors[0], 'color')
    return G


def criar_ciclos_clausula(G, clausula, count_clausula):
    """Liga os literais da clausula em um ciclo passando pelo vertice C_j."""
    for i in range(len(clausula)):
        variavel = f"C{count_clausula}L{i + 1}{clausula[i]}"  # C1L1X1, ...
        G.add_node(variavel)
        if i == 0:
            G.add_edge(f"C{count_clausula}", variavel)
        elif i == len(clausula) - 1:
            G.add_edge(f"C{count_clausula}", variavel)
            G.add_edge(f"C{count_clausula}L{i}{clausula[i - 1]}", variavel)
        else:
            G.add_edge(f"C{count_clausula}L{i}{clausula[i - 1]}", variavel)


def criar_vertices_variavel(formula, G):
    """Cria X_i, X_i' e liga X_i a todos os literais que o mencionam.

    [corrigido] na versao original este bloco estava solto no nivel do modulo,
    sem `def`: `reducao` chamava `criar_vertices_variavel`, que nunca existia,
    e o corpo rodava uma unica vez na importacao, com `formula` e `G`
    indefinidos (NameError).
    """
    for variavel in formula["variaveis"]:
        G.add_node(variavel)                    # X1, X2, X3, ...
        G.add_node(f"{variavel}'")              # X1', X2', X3', ...
        G.add_edge(variavel, f"{variavel}'")    # X1 - X1', X2 - X2', ...
        # [corrigido] iterar sobre G.nodes enquanto se altera o grafo, e
        # testar `variavel in vertice` por substring: com 10+ variaveis "X1"
        # casaria dentro de "X10". O nome do literal termina na variavel, logo
        # `endswith` e o teste correto.
        for vertice in list(G.nodes):
            if vertice != variavel and vertice.endswith(variavel):
                G.add_edge(variavel, vertice)


def montar_formula(clausulas, total_variaveis):
    """Monta o dicionario da formula com as variaveis X1..Xn sem valoracao."""
    return {
        'clausulas': clausulas,
        'variaveis': [f"X{i + 1}" for i in range(total_variaveis)],
        'valoracao': {f"X{i + 1}": None for i in range(total_variaveis)},
    }


# Instancia pequena, usada por padrao em `jogo.py`: 9 vertices, que o minimax
# resolve em tempo aceitavel.
cnf_pequena = montar_formula([["X1", "X2", "X1"]], 2)

# Instancia do exemplo original (6 variaveis, 2 clausulas de 6 literais).
# Gera 27 vertices; a busca exaustiva do jogo guloso nao termina em tempo
# razoavel nesse tamanho -- ela esta aqui so como exemplo de construcao.
pos_cnf_phi = montar_formula(
    [
        ["X1", "X2", "X2", "X2", "X2", "X1"],
        ["X1", "X2", "X3", "X4", "X5", "X6"],
    ],
    6,
)


if __name__ == "__main__":
    for nome, formula in (("cnf_pequena", cnf_pequena),
                          ("pos_cnf_phi", pos_cnf_phi)):
        G = reducao(formula)
        print(f"{nome}: {G.number_of_nodes()} vertices, "
              f"{G.number_of_edges()} arestas")
        print(f"  {sorted(G.nodes)}")
