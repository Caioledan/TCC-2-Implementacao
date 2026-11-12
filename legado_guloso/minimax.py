"""Jogo de Coloracao GULOSA -- nucleo do minimax e utilidades de coloracao.

ATENCAO: este pacote `legado_guloso` NAO implementa o jogo do TCC.

Aqui cada jogador so escolhe o VERTICE; a cor e imposta pelo algoritmo guloso
(a menor cor que nenhum vizinho usa) e a unica restricao e a coloracao propria
(vizinhos com cores distintas). E o jogo de coloracao gulosa que aparece nas
provas de PSPACE-completude (Costa et al., 2020), junto com a reducao a partir
de formulas POS-CNF em `reducao.py`.

O Jogo de Coloracao Harmonica do TCC esta em `../jch.py`: la o jogador escolhe
vertice E cor, e valem as restricoes de distancia 2 e de unicidade de pares de
cores nas arestas.

Este codigo foi mantido apenas como referencia de modelagem. As correcoes
feitas em relacao a versao original estao marcadas com "[corrigido]".
"""

# [corrigido] a paleta original tinha so 4 cores e `pegar_menor_cor` estourava
# com KeyError em grafos de grau alto.
_PALETA = ['red', 'green', 'blue', 'yellow', 'orange', 'purple',
           'brown', 'pink', 'olive', 'cyan', 'magenta', 'teal']

colors = {0: 'gray'}  # a cor cinza representa os vertices nao coloridos
for _i, _nome in enumerate(_PALETA, start=1):
    colors[_i] = _nome

MAX_CORES = len(_PALETA)

jogadas = {
    'Alice': 0,
    'Bob': 1
}


def minimax(G, k, jogada, memo=None):
    """Devolve (alice_vence, motivo, vertice, cor) com jogo otimo.

    [corrigido] a versao original comparava `minimax(...) == True`, mas a
    funcao devolve uma TUPLA -- e `tupla == True` e sempre False. Na pratica
    nenhum dos dois ramos recursivos disparava e o resultado era sempre o
    valor de fallback. Agora se compara `minimax(...)[0]`.

    [corrigido] acrescentada memoizacao: sem ela, a arvore tem ordem n! e nem
    as instancias pequenas da reducao terminam.
    """
    if memo is None:
        memo = {}

    if grafo_colorido(G, k):
        return True, "AEND", None, None
    if vertice_nao_colorivel(G, k)[0]:
        return False, "BEND", None, None

    chave = (tuple(G.nodes[v]["color"] for v in G.nodes), jogada)
    if chave in memo:
        return memo[chave]

    vertices_nao_coloridos = pegar_vertices_nao_coloridos(G)

    if jogada == jogadas["Alice"]:
        resultado = (False, "A", None, None)
        for vertice in vertices_nao_coloridos:
            colorir_vertice(G, vertice)
            cor = G.nodes[vertice]["color"]
            venceu = minimax(G, k, jogadas["Bob"], memo)[0]   # [corrigido]
            descolorir_vertice(G, vertice)
            if venceu:
                resultado = (True, "A", vertice, cor)
                break
    else:
        resultado = (True, "B", None, None)
        for vertice in vertices_nao_coloridos:
            colorir_vertice(G, vertice)
            cor = G.nodes[vertice]["color"]
            venceu = minimax(G, k, jogadas["Alice"], memo)[0]  # [corrigido]
            descolorir_vertice(G, vertice)
            if not venceu:
                resultado = (False, "B", vertice, cor)
                break

    memo[chave] = resultado
    return resultado


def grafo_colorido(G, qtd_cores):
    """True se todos os vertices tem cor e nenhuma passa de `qtd_cores`.

    [corrigido] a versao original testava `colors[qtd_cores + 1]`, o que
    levantava KeyError quando qtd_cores chegava ao fim da paleta e so
    detectava o estouro de UMA cor acima do orcamento.
    """
    permitidas = {colors[c] for c in range(1, qtd_cores + 1)}
    for vertice in G.nodes:
        if G.nodes[vertice]["color"] not in permitidas:
            return False
    return True


def vertice_nao_colorivel(G, k):
    """Procura um vertice sem cor que nao caiba em {1, ..., k}.

    [corrigido] a versao original tambem testava vertices JA coloridos e
    comparava `len(cores) >= k`, o que da falso positivo quando algum vizinho
    usa uma cor acima de k. Agora exige que todas as k cores estejam ocupadas
    na vizinhanca de um vertice ainda sem cor.
    """
    for vertice in G.nodes:
        if G.nodes[vertice]["color"] != colors[0]:
            continue
        cores_vizinhas = {G.nodes[vizinho]["color"]
                          for vizinho in G.neighbors(vertice)}
        if all(colors[c] in cores_vizinhas for c in range(1, k + 1)):
            return True, vertice
    return False, None


def pegar_vertices_nao_coloridos(G):
    return [vertice for vertice in G.nodes
            if G.nodes[vertice]["color"] == colors[0]]


def colorir_vertice(G, vertice):
    G.nodes[vertice]["color"] = colors[pegar_menor_cor(G, vertice)]


def pegar_menor_cor(G, vertice):
    cor = 1
    while cor <= MAX_CORES and verificar_cores_vizinhas(G, vertice, colors[cor]):
        cor += 1
    if cor > MAX_CORES:                                        # [corrigido]
        raise RuntimeError(
            f"a paleta de {MAX_CORES} cores acabou ao colorir {vertice}; "
            f"acrescente cores em _PALETA")
    return cor


def verificar_cores_vizinhas(G, vertice, cor):
    for vizinho in G.neighbors(vertice):
        if cor == G.nodes[vizinho]["color"]:
            return True
    return False


def descolorir_vertice(G, vertice):
    G.nodes[vertice]["color"] = colors[0]  # cinza
