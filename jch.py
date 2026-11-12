"""Jogo de Coloracao Harmonica (JCH) em caminhos P_n e ciclos C_n.

Nucleo do TCC "Jogo de Coloracao Harmonica em Caminhos e Ciclos".

Regras implementadas (Sales et al., 2024), conforme o Capitulo 1 do documento:
    Dados um grafo G e um inteiro k > 0, Alice e Bob alternam turnos (Alice
    comeca) escolhendo um vertice NAO colorido v e uma cor c em {1, ..., k}
    tal que a coloracao parcial continue harmonica:

    (a) nenhum vertice a distancia no maximo 2 de v ja possui a cor c; e
    (b) nenhuma aresta ja colorida usa o par de cores {c, c(u)} que seria
        criado por alguma aresta vu incidente a v.

    Alice vence se todos os vertices forem coloridos; caso contrario Bob vence.
    O numero cromatico harmonico do jogo chi_hg(G) e o menor k para o qual
    Alice possui estrategia vencedora.

Observacao sobre o termino antecipado: as restricoes do jogo sao monotonas
(colorir um vertice so remove opcoes dos demais, nunca adiciona). Logo, assim
que algum vertice nao colorido fica sem nenhuma cor legal, ele jamais voltara a
ser colorivel e a partida ja esta decidida a favor de Bob. Isso permite podar a
arvore bem antes de chegar a um estado sem jogadas.
"""

from __future__ import annotations

import time
from math import ceil

import networkx as nx

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

ALICE = 0
BOB = 1
NOME_JOGADOR = {ALICE: "Alice", BOB: "Bob"}

SEM_COR = 0  # 0 representa "vertice ainda nao colorido"


# ---------------------------------------------------------------------------
# Topologias (Secao 5.1: parametrizacao deterministica por n)
# ---------------------------------------------------------------------------

def caminho(n: int) -> nx.Graph:
    """Caminho P_n com vertices 0..n-1 e arestas (i, i+1)."""
    if n < 1:
        raise ValueError("P_n exige n >= 1")
    return nx.path_graph(n)


def ciclo(n: int) -> nx.Graph:
    """Ciclo C_n com vertices 0..n-1, incluindo a aresta (n-1, 0)."""
    if n < 3:
        raise ValueError("C_n exige n >= 3")
    return nx.cycle_graph(n)


def construir(topologia: str, n: int) -> nx.Graph:
    """Constroi 'caminho' ou 'ciclo' a partir do nome."""
    if topologia == "caminho":
        return caminho(n)
    if topologia == "ciclo":
        return ciclo(n)
    raise ValueError("topologia deve ser 'caminho' ou 'ciclo'")


def rotulo(topologia: str, n: int) -> str:
    return f"{'P' if topologia == 'caminho' else 'C'}_{n}"


# ---------------------------------------------------------------------------
# Automorfismos usados para canonizar estados (reducao de simetria)
# ---------------------------------------------------------------------------

def automorfismos_caminho(n: int) -> list[tuple[int, ...]]:
    """Identidade e reflexao: Aut(P_n) tem ordem 2 (ordem 1 se n == 1)."""
    identidade = tuple(range(n))
    if n <= 1:
        return [identidade]
    return [identidade, tuple(range(n - 1, -1, -1))]


def automorfismos_ciclo(n: int) -> list[tuple[int, ...]]:
    """Grupo diedral D_n: n rotacoes e n reflexoes."""
    autos = []
    for s in range(n):
        autos.append(tuple((i + s) % n for i in range(n)))
        autos.append(tuple((s - i) % n for i in range(n)))
    return autos


def automorfismos(topologia: str, n: int) -> list[tuple[int, ...]]:
    return (automorfismos_caminho(n) if topologia == "caminho"
            else automorfismos_ciclo(n))


def escolher_automorfismos(topologia: str, n: int, usar_simetria="auto"):
    """Decide se o estado e canonizado pelos automorfismos do grafo.

    ATENCAO: isto NAO e uma otimizacao pura, e uma TROCA -- compra memoria
    pagando com tempo. Canonizar exige testar |Aut(G)| permutacoes por no.

    Medido nesta implementacao:

      * C_15: com canonizacao 416s / 7,4M nos / 85 MB;
              sem canonizacao  164s / 29,2M nos / 375 MB.
              -> 2,5x mais RAPIDO sem ela, e 4,4x mais memoria.
      * P_13: Aut(P_n) tem so 2 elementos e corta ~15% dos nos, bem menos
              que o custo da chave canonica. Perde nas duas pontas.

    O padrao "auto" liga em ciclos e desliga em caminhos, ou seja, escolhe a
    opcao que gasta menos MEMORIA -- estourar a RAM mata o processo, enquanto
    lento so demora. Se a maquina tiver RAM de sobra e o job tiver limite de
    tempo (o caso tipico num cluster), passe False e ganhe o tempo de volta.
    """
    if usar_simetria == "auto":
        usar_simetria = (topologia == "ciclo")
    return automorfismos(topologia, n) if usar_simetria else None


def representantes_de_vertice(n: int, autos) -> list[int] | None:
    """Um vertice por orbita do grupo de automorfismos.

    Serve para podar a PRIMEIRA jogada de Alice. Com o tabuleiro vazio, jogar
    em v ou na imagem de v por um automorfismo leva a posicoes isomorfas, logo
    basta analisar um representante de cada orbita:

      * em P_n a reflexao emparelha v_i com v_{n+1-i}, entao basta ir do
        primeiro vertice ate o do meio -- a outra metade e espelhada;
      * em C_n o grupo diedral e transitivo, entao basta o vertice v1.

    Essa reducao e barata e vale mesmo quando a canonizacao por automorfismo
    esta desligada (o caso dos caminhos), porque custa uma unica conta antes
    da busca comecar, e nao uma chave canonica em cada no.
    """
    if not autos:
        return None
    visto = [False] * n
    reps = []
    for v in range(n):
        if visto[v]:
            continue
        reps.append(v)
        for perm in autos:          # o grupo e fechado sob inversa, logo
            visto[perm[v]] = True   # {perm[v]} e exatamente a orbita de v
    return reps


def normalizar_cores(cores) -> tuple[int, ...]:
    """Renomeia as cores na ordem em que aparecem ao varrer v1, v2, ..., vn.

    Duas coloracoes que diferem apenas por uma permutacao de cores descrevem
    exatamente o mesmo jogo e devem cair na mesma chave de memoria. Note que
    isso NAO e automatico: `cores_legais` introduz as cores em ordem crescente
    no tempo, e nao em ordem crescente de indice de vertice -- colorir v6 com 1
    e depois v1 com 2 produz (2, ..., 1, ...), que so vira (1, ..., 2, ...)
    depois desta normalizacao.
    """
    mapa = {SEM_COR: SEM_COR}
    proxima = 1
    saida = []
    for c in cores:
        m = mapa.get(c)
        if m is None:
            m = proxima
            mapa[c] = m
            proxima += 1
        saida.append(m)
    return tuple(saida)


# ---------------------------------------------------------------------------
# Estado do jogo (Secao 5.1: sistema de transicao de estados)
# ---------------------------------------------------------------------------

class EstadoJCH:
    """Estado do Jogo de Coloracao Harmonica.

    Guarda a topologia estatica, a coloracao parcial e os pares de cores ja
    consumidos pelas arestas. As transicoes sao feitas in-place com
    `aplicar`/`desfazer` (make/unmake move) para evitar copiar o grafo a cada
    no da arvore de busca.
    """

    __slots__ = ("G", "n", "k", "cores", "adj", "n2", "pares",
                 "contagem", "qtd_coloridos", "autos")

    def __init__(self, G: nx.Graph, k: int,
                 autos: list[tuple[int, ...]] | None = None):
        if sorted(G.nodes) != list(range(G.number_of_nodes())):
            raise ValueError("os vertices de G devem ser 0..n-1")
        if k < 1:
            raise ValueError("k deve ser >= 1")

        self.G = G
        self.n = G.number_of_nodes()
        self.k = k
        self.cores = [SEM_COR] * self.n
        self.adj = [tuple(G[v]) for v in range(self.n)]
        # Vizinhanca fechada de raio 2 sem o proprio vertice (regra (a)).
        self.n2 = [
            tuple(u for u in nx.single_source_shortest_path_length(G, v, cutoff=2)
                  if u != v)
            for v in range(self.n)
        ]
        self.pares: set[tuple[int, int]] = set()
        # contagem[c] = quantos vertices usam a cor c (indice 0 nao usado)
        self.contagem = [0] * (k + 1)
        self.qtd_coloridos = 0
        self.autos = autos

    # -- consultas ----------------------------------------------------------

    def completo(self) -> bool:
        return self.qtd_coloridos == self.n

    def candidatas(self, todas: bool = False) -> list[int]:
        """Cores que vale a pena considerar, antes de testar (a) e (b).

        Reducao de simetria: duas cores ainda NAO usadas em lugar nenhum sao
        indistinguiveis -- trocar os rotulos de uma pela outra leva o estado
        nele mesmo. Logo basta considerar as cores ja usadas mais UMA cor
        nova, o que corta drasticamente o fator de ramificacao sem alterar o
        valor do jogo.

        `todas=True` devolve as k cores; use so na interface com uma pessoa,
        que naturalmente quer poder escolher a cor 4 mesmo que ela seja
        equivalente a cor 3 do ponto de vista do jogo.
        """
        if todas:
            return list(range(1, self.k + 1))
        contagem = self.contagem
        candidatas = []
        nova = False
        for c in range(1, self.k + 1):
            if contagem[c]:
                candidatas.append(c)
            elif not nova:
                candidatas.append(c)
                nova = True
        return candidatas

    def cores_legais(self, v: int, todas: bool = False) -> list[int]:
        """Cores que podem ser atribuidas a v respeitando (a) e (b)."""
        cores = self.cores

        # Regra (a): mascara de bits com as cores presentes ate distancia 2.
        # O bit 0 corresponde a SEM_COR e nunca e consultado (c comeca em 1).
        proibidas = 0
        for u in self.n2[v]:
            proibidas |= 1 << cores[u]

        pares = self.pares
        vizinhos = [cores[u] for u in self.adj[v] if cores[u] != SEM_COR]

        legais = []
        for c in self.candidatas(todas):
            if proibidas >> c & 1:
                continue
            for cu in vizinhos:                      # regra (b)
                if ((c, cu) if c < cu else (cu, c)) in pares:
                    break
            else:
                legais.append(c)
        return legais

    def jogadas_ou_bloqueio(self, todas: bool = False) -> tuple[list[tuple[int, int]], int]:
        """Gera as jogadas legais detectando bloqueio na mesma varredura.

        Devolve ([], v) assim que encontra um vertice nao colorido v sem
        nenhuma cor legal (Bob ja venceu), ou (jogadas, -1) caso contrario.
        Fazer as duas coisas juntas evita percorrer os vertices duas vezes por
        no da arvore de busca.
        """
        jogadas = []
        cores = self.cores
        for v in range(self.n):
            if cores[v] != SEM_COR:
                continue
            legais = self.cores_legais(v, todas)
            if not legais:
                return [], v
            for c in legais:
                jogadas.append((v, c))
        return jogadas, -1

    def vertice_bloqueado(self) -> int:
        """Primeiro vertice nao colorido sem nenhuma cor legal, ou -1."""
        return self.jogadas_ou_bloqueio()[1]

    def jogadas_legais(self, todas: bool = False) -> list[tuple[int, int]]:
        """Todos os pares (vertice, cor) legais no estado atual."""
        return self.jogadas_ou_bloqueio(todas)[0]

    def liberdade(self) -> tuple[int, int]:
        """(menor numero de cores disponiveis, total disponivel).

        Usada para ordenar jogadas: Bob quer minimizar, Alice quer maximizar.
        """
        minimo = 10 ** 9
        total = 0
        for v in range(self.n):
            if self.cores[v] == SEM_COR:
                q = len(self.cores_legais(v))
                total += q
                if q < minimo:
                    minimo = q
        if minimo == 10 ** 9:
            minimo = 0
        return (minimo, total)

    def chave(self, jogador: int) -> bytes:
        """Chave canonica do estado, modulo troca de cores e automorfismo.

        Devolve `bytes` (um byte por vertice, mais um do jogador da vez) em
        vez de uma tupla. Sao os mesmos dados, mas uma tupla de n inteiros
        ocupa ~216 bytes contra ~47 do bytes equivalente, e a memoria da busca
        chega a dezenas de milhoes de entradas -- o formato da chave e, na
        pratica, o que decide ate que n da para ir.

        O valor do jogo e invariante por permutacao das cores e por
        automorfismo do grafo, entao o representante canonico e a menor
        coloracao normalizada dentre todas as imagens do estado.
        """
        cores = self.cores
        n = self.n
        sufixo = b"\x01" if jogador else b"\x00"

        if not self.autos:
            mapa = {SEM_COR: SEM_COR}
            proxima = 1
            saida = bytearray(n)
            for i in range(n):
                c = cores[i]
                m = mapa.get(c)
                if m is None:
                    m = proxima
                    mapa[c] = m
                    proxima += 1
                saida[i] = m
            return bytes(saida) + sufixo

        melhor = None
        for perm in self.autos:
            mapa = {SEM_COR: SEM_COR}
            proxima = 1
            cand = bytearray(n)
            for i in range(n):
                c = cores[perm[i]]
                m = mapa.get(c)
                if m is None:
                    m = proxima
                    mapa[c] = m
                    proxima += 1
                cand[i] = m
            cand = bytes(cand)
            if melhor is None or cand < melhor:
                melhor = cand
        return melhor + sufixo

    # -- transicoes ---------------------------------------------------------

    def aplicar(self, v: int, c: int):
        """Colore v com c e devolve o registro necessario para desfazer."""
        novos = []
        for u in self.adj[v]:
            cu = self.cores[u]
            if cu != SEM_COR:
                novos.append((c, cu) if c < cu else (cu, c))
        self.pares.update(novos)
        self.cores[v] = c
        self.contagem[c] += 1
        self.qtd_coloridos += 1
        return novos

    def desfazer(self, v: int, registro) -> None:
        self.pares.difference_update(registro)
        self.contagem[self.cores[v]] -= 1
        self.cores[v] = SEM_COR
        self.qtd_coloridos -= 1

    def coloracao(self) -> dict[int, int]:
        return {v: self.cores[v] for v in range(self.n)}


# ---------------------------------------------------------------------------
# Busca adversarial (Secao 5.2: Minimax com poda Alfa-Beta)
# ---------------------------------------------------------------------------

class Contexto:
    """Acumula as metricas de desempenho exigidas na Secao 5.4."""

    __slots__ = ("memo", "nos", "podas", "acertos_memo", "usar_memo",
                 "ordenar", "reps_raiz", "margem_memo", "killers")

    def __init__(self, usar_memo: bool = True, ordenar: bool = False,
                 reps_raiz=None, margem_memo: int = 1, n_killers: int = 0):
        self.memo: dict = {}
        self.nos = 0
        self.podas = 0
        self.acertos_memo = 0
        self.usar_memo = usar_memo
        self.ordenar = ordenar
        # vertices permitidos na primeira jogada (um por orbita), ou None
        self.reps_raiz = reps_raiz
        # so memoiza estados com pelo menos esta quantidade de vertices ainda
        # sem cor (ver a discussao em `_alfa_beta`)
        self.margem_memo = margem_memo
        # Heuristica killer: por profundidade, as ultimas jogadas que
        # provocaram corte. Nao muda o resultado, so a ordem de visita.
        #
        # Desligada por padrao porque MEDIU PIOR. Em P_13 com k=7: 12,2s e
        # 1.519.570 nos sem ela, contra 14,8s e 1.576.753 com ela; em k=6 a
        # diferenca chega a 5,4s contra 9,1s. O motivo e que a tabela de
        # transposicao ja resolve as transposicoes, e reordenar as jogadas
        # desorganiza a ordem em que a memoria e preenchida -- perde-se mais
        # em acertos de memoria do que se ganha em cortes. Fica disponivel
        # para reproduzir a medicao.
        self.killers = ([[] for _ in range(n_killers + 1)]
                        if n_killers else None)

    def registrar_killer(self, profundidade: int, jogada) -> None:
        lista = self.killers[profundidade]
        if jogada in lista:
            return
        lista.insert(0, jogada)
        del lista[2:]                       # guarda as duas mais recentes


def _ordenar_jogadas(est: EstadoJCH, jogador: int,
                     jogadas: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Ordena as jogadas para que a poda Alfa-Beta corte mais cedo.

    Bob (MIN) tenta primeiro as jogadas que mais estrangulam o grafo; Alice
    (MAX) tenta primeiro as que preservam mais liberdade. A ordem nao altera o
    resultado da busca, apenas o numero de nos expandidos.
    """
    pontuadas = []
    for (v, c) in jogadas:
        registro = est.aplicar(v, c)
        pontuadas.append((est.liberdade(), v, c))
        est.desfazer(v, registro)
    pontuadas.sort(reverse=(jogador == ALICE))
    return [(v, c) for _, v, c in pontuadas]


def _alfa_beta(est: EstadoJCH, jogador: int, alfa: bool, beta: bool,
               ctx: Contexto) -> bool:
    """Devolve True se Alice vence a partir deste estado com jogo otimo.

    Alice e o jogador MAX (quer terminar a coloracao, valor True) e Bob e o
    jogador MIN (quer travar o grafo, valor False). Como o valor do jogo e
    booleano e a janela inicial (False, True) e total, a janela nunca se
    estreita antes do corte -- os valores devolvidos sao sempre exatos, o que
    torna seguro memoiza-los.

    (Atencao para o TCC II: ao introduzir limite de profundidade + heuristica
    com valores reais, a janela passa a estreitar e a memoria precisara
    guardar limitantes -- flags EXATO/LIMITE_INF/LIMITE_SUP -- e a
    profundidade como parte da chave.)
    """
    ctx.nos += 1

    if est.completo():
        return True

    # A consulta a memoria vem ANTES da deteccao de bloqueio e da geracao de
    # jogadas: as duas exigem calcular as cores legais de todos os vertices
    # nao coloridos, trabalho que o acerto de memoria dispensa por completo.
    # Perto das folhas nao vale a pena memoizar: num estado com 2 vertices
    # sem cor a subarvore tem meia duzia de nos -- refaze-la custa menos do
    # que os ~47 bytes da entrada. E justamente onde estao quase todas as
    # entradas (medido em P_13: 79% da memoria esta nas tres profundidades
    # mais fundas), entao essa margem e o que mais reduz o consumo.
    chave = None
    if ctx.usar_memo and est.n - est.qtd_coloridos >= ctx.margem_memo:
        chave = est.chave(jogador)
        guardado = ctx.memo.get(chave)
        if guardado is not None:
            ctx.acertos_memo += 1
            return guardado

    jogadas, bloqueado = est.jogadas_ou_bloqueio()
    if bloqueado >= 0 or not jogadas:
        if chave is not None:
            ctx.memo[chave] = False
        return False

    if ctx.reps_raiz is not None and est.qtd_coloridos == 0:
        # primeira jogada: um vertice por orbita basta (ver
        # `representantes_de_vertice`)
        jogadas = [(v, c) for (v, c) in jogadas if v in ctx.reps_raiz]

    if ctx.ordenar and len(jogadas) > 1:
        jogadas = _ordenar_jogadas(est, jogador, jogadas)
    elif ctx.killers is not None and len(jogadas) > 1:
        # tenta primeiro o que ja cortou nesta profundidade: num ramo em que
        # Bob vence, a refutacao costuma ser a mesma jogada em posicoes
        # irmas, e acha-la cedo dispensa o resto da lista
        mortais = ctx.killers[est.qtd_coloridos]
        if mortais:
            na_frente = [j for j in jogadas if j in mortais]
            if na_frente:
                jogadas = na_frente + [j for j in jogadas if j not in mortais]

    if jogador == ALICE:
        valor = False
        for (v, c) in jogadas:
            registro = est.aplicar(v, c)
            filho = _alfa_beta(est, BOB, alfa, beta, ctx)
            est.desfazer(v, registro)
            if filho:
                valor = True
            if valor > alfa:
                alfa = valor
            if alfa >= beta:          # poda beta
                ctx.podas += 1
                if ctx.killers is not None:
                    ctx.registrar_killer(est.qtd_coloridos, (v, c))
                break
    else:
        valor = True
        for (v, c) in jogadas:
            registro = est.aplicar(v, c)
            filho = _alfa_beta(est, ALICE, alfa, beta, ctx)
            est.desfazer(v, registro)
            if not filho:
                valor = False
            if valor < beta:
                beta = valor
            if beta <= alfa:          # poda alfa
                ctx.podas += 1
                if ctx.killers is not None:
                    ctx.registrar_killer(est.qtd_coloridos, (v, c))
                break

    if chave is not None:
        ctx.memo[chave] = valor
    return valor


def alice_vence(G: nx.Graph, k: int, autos=None, usar_memo: bool = True,
                ordenar: bool = False, autos_raiz=None,
                margem_memo: int = 1,
                usar_killers: bool = False) -> tuple[bool, dict]:
    """Decide se Alice tem estrategia vencedora em G com k cores.

    `autos` canoniza TODO estado antes de consultar a memoria; `autos_raiz` so
    poda a primeira jogada. Os dois sao independentes de proposito: em
    caminhos a canonizacao completa nao se paga, mas a poda da raiz sim.

    Devolve (venceu, metricas).
    """
    est = EstadoJCH(G, k, autos)
    reps = representantes_de_vertice(G.number_of_nodes(), autos_raiz)
    ctx = Contexto(usar_memo=usar_memo, ordenar=ordenar,
                   reps_raiz=set(reps) if reps is not None else None,
                   margem_memo=margem_memo,
                   n_killers=G.number_of_nodes() if usar_killers else 0)
    inicio = time.perf_counter()
    venceu = _alfa_beta(est, ALICE, False, True, ctx)
    duracao = time.perf_counter() - inicio
    return venceu, {
        "k": k,
        "venceu": venceu,
        "nos": ctx.nos,
        "podas": ctx.podas,
        "acertos_memo": ctx.acertos_memo,
        "estados_memo": len(ctx.memo),
        "segundos": duracao,
    }


def _resolver_subarvore(tarefa):
    """Resolve UMA jogada inicial de Alice. Executada num processo separado.

    Precisa estar no nivel do modulo para ser serializavel pelo
    multiprocessing (no Windows os processos sao criados por `spawn`, que
    reimporta este modulo em vez de clonar a memoria do pai).
    """
    import os

    G, k, autos, v, c, margem_memo = tarefa
    # time.time() e nao perf_counter(): precisa ser comparavel ENTRE processos
    # para provar que eles rodaram de fato ao mesmo tempo
    t0 = time.time()
    est = EstadoJCH(G, k, autos)
    est.aplicar(v, c)
    ctx = Contexto(margem_memo=margem_memo)
    venceu = _alfa_beta(est, BOB, False, True, ctx)
    return (venceu, v, c, ctx.nos, ctx.podas, ctx.acertos_memo, len(ctx.memo),
            os.getpid(), t0, time.time())


def alice_vence_paralelo(G: nx.Graph, k: int, autos=None, autos_raiz=None,
                         processos: int | None = None, margem_memo: int = 1,
                         verboso: bool = False) -> tuple[bool, dict]:
    """Como `alice_vence`, mas com as jogadas iniciais em processos paralelos.

    Alice vence se ALGUMA primeira jogada levar a vitoria, entao as jogadas da
    raiz sao independentes e podem ser distribuidas. Assim que uma devolve
    vitoria, as que ainda nao comecaram sao canceladas.

    ATENCAO AO CUSTO DE MEMORIA. Cada processo monta a sua propria tabela de
    transposicao, e medindo em P_13 cada uma fica quase do tamanho da tabela
    inteira da versao sequencial -- o pico de RAM e aproximadamente
    `processos` vezes o da `alice_vence`. Limite `processos` ao que couber na
    memoria fisica da maquina: paginar uma tabela hash em disco e muito pior
    do que rodar sequencial.

    Medido em P_13 (7 subarvores): 1,3x mais rapido quando Bob vence (todas as
    subarvores precisam ser resolvidas) e 0,9x quando Alice vence (as demais
    viram trabalho descartado). Veja `--processos` em experimentos.py.
    """
    from concurrent.futures import ProcessPoolExecutor, as_completed

    est = EstadoJCH(G, k, autos)
    jogadas, bloqueado = est.jogadas_ou_bloqueio()
    if bloqueado >= 0 or not jogadas:
        return False, {"k": k, "venceu": False, "nos": 1, "podas": 0,
                       "acertos_memo": 0, "estados_memo": 0, "segundos": 0.0,
                       "subarvores": 0, "processos": 0}

    reps = representantes_de_vertice(G.number_of_nodes(), autos_raiz)
    if reps is not None:
        permitidos = set(reps)
        jogadas = [(v, c) for (v, c) in jogadas if v in permitidos]

    inicio = time.perf_counter()
    totais = {"nos": 0, "podas": 0, "acertos_memo": 0, "estados_memo": 0}
    venceu = False
    resolvidas = 0
    janelas = []        # (v, c, pid, inicio, fim, nos, venceu) por subarvore

    tarefas = [(G, k, autos, v, c, margem_memo) for (v, c) in jogadas]
    with ProcessPoolExecutor(max_workers=processos) as executor:
        futuros = {executor.submit(_resolver_subarvore, t): t[3]
                   for t in tarefas}
        for futuro in as_completed(futuros):
            (r_venceu, v, c, nos, podas, acertos, estados,
             pid, t0, t1) = futuro.result()
            resolvidas += 1
            totais["nos"] += nos
            totais["podas"] += podas
            totais["acertos_memo"] += acertos
            # pico de memoria: as tabelas coexistem, entao somam-se
            totais["estados_memo"] += estados
            janelas.append((v, c, pid, t0, t1, nos, r_venceu))
            if verboso:
                print(f"      v{v + 1} cor {c}: "
                      f"{'Alice vence' if r_venceu else 'Bob vence'} "
                      f"({nos:,} nos, pid {pid}, {t1 - t0:.1f}s)", flush=True)
            if r_venceu:
                venceu = True
                for pendente in futuros:        # cancela o que nao comecou
                    pendente.cancel()
                break

    return venceu, {
        "k": k,
        "venceu": venceu,
        "nos": totais["nos"] + 1,               # +1 pela propria raiz
        "podas": totais["podas"],
        "acertos_memo": totais["acertos_memo"],
        "estados_memo": totais["estados_memo"],
        "segundos": time.perf_counter() - inicio,
        "subarvores": f"{resolvidas}/{len(tarefas)}",
        "processos": processos or "auto",
        "janelas": janelas,
    }


def melhor_jogada(est: EstadoJCH, jogador: int, usar_memo: bool = True,
                  ordenar: bool = False):
    """Melhor jogada para `jogador` no estado atual.

    Devolve (vertice, cor, alice_vence_depois) ou (None, None, valor) se nao
    houver jogada legal.
    """
    ctx = Contexto(usar_memo=usar_memo, ordenar=ordenar)
    jogadas = est.jogadas_legais()
    if not jogadas:
        return None, None, est.completo()
    if ordenar and len(jogadas) > 1:
        jogadas = _ordenar_jogadas(est, jogador, jogadas)

    alvo = (jogador == ALICE)  # Alice procura True; Bob procura False
    melhor = None
    for (v, c) in jogadas:
        registro = est.aplicar(v, c)
        valor = _alfa_beta(est, BOB if jogador == ALICE else ALICE,
                           False, True, ctx)
        est.desfazer(v, registro)
        if melhor is None:
            melhor = (v, c, valor)
        if valor == alvo:
            return v, c, valor
    return melhor


# ---------------------------------------------------------------------------
# chi_hg
# ---------------------------------------------------------------------------

def limites_teoricos(n: int) -> tuple[int, int]:
    """Limites de Sales et al. (2024), Equacoes 4.1/4.2 do documento.

        4*floor(n/12) + 1 <= chi_hg <= 2*(n+3)/3
    """
    inferior = 4 * (n // 12) + 1
    superior = ceil(2 * (n + 3) / 3)
    return inferior, superior


def numero_cromatico_harmonico_de_jogo(topologia: str, n: int,
                                       k_min: int | None = None,
                                       k_max: int | None = None,
                                       usar_simetria="auto",
                                       usar_memo: bool = True,
                                       ordenar: bool = False,
                                       margem_memo: int = 1,
                                       processos: int | None = None,
                                       verboso: bool = False):
    """Menor k para o qual Alice vence -- ou seja, chi_hg(P_n) / chi_hg(C_n).

    Devolve (k, historico) onde historico lista as metricas de cada k testado.
    k = None significa que nenhum k ate k_max funcionou.

    Aviso metodologico: a busca devolve o PRIMEIRO k em que Alice vence. Isso
    so coincide com chi_hg se o jogo for monotono em k (Alice vencer com k
    implicar vencer com k+1), o que ainda nao esta provado para o JCH.
    `testes.teste_monotonicidade` verifica essa hipotese empiricamente.
    """
    G = construir(topologia, n)
    autos = escolher_automorfismos(topologia, n, usar_simetria)
    autos_raiz = automorfismos(topologia, n)   # poda da raiz: sempre vale

    _, sup_teorico = limites_teoricos(n)
    if k_min is None:
        k_min = 1
    if k_max is None:
        k_max = max(sup_teorico, n)

    historico = []
    for k in range(k_min, k_max + 1):
        if processos:
            venceu, m = alice_vence_paralelo(
                G, k, autos=autos, autos_raiz=autos_raiz,
                processos=processos, margem_memo=margem_memo, verboso=verboso)
        else:
            venceu, m = alice_vence(G, k, autos=autos, usar_memo=usar_memo,
                                    ordenar=ordenar, autos_raiz=autos_raiz,
                                    margem_memo=margem_memo)
        historico.append(m)
        if verboso:
            print(f"    k={k:<3} {'Alice vence' if venceu else 'Bob vence  '} "
                  f"| nos={m['nos']:<9} podas={m['podas']:<8} "
                  f"tempo={m['segundos']:.3f}s")
        if venceu:
            return k, historico
    return None, historico


# ---------------------------------------------------------------------------
# Visualizacao
# ---------------------------------------------------------------------------

PALETA = ["#d62728", "#2ca02c", "#1f77b4", "#ff7f0e", "#9467bd",
          "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
          "#393b79", "#637939", "#8c6d31", "#843c39", "#7b4173"]


def cor_hex(c: int) -> str:
    if c == SEM_COR:
        return "#dddddd"
    return PALETA[(c - 1) % len(PALETA)]


def mostrar_grafo(G: nx.Graph, cores, topologia: str = "caminho",
                  titulo: str = "", arquivo: str | None = None,
                  bloquear: bool = True) -> None:
    """Desenha o grafo com a coloracao parcial atual.

    `cores` pode ser uma lista indexada por vertice ou um dict vertice -> cor.
    """
    import matplotlib
    if arquivo:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = G.number_of_nodes()
    if topologia == "ciclo":
        pos = nx.circular_layout(G)
    else:
        pos = {v: (v, 0) for v in range(n)}

    valores = cores if isinstance(cores, dict) else {v: cores[v] for v in range(n)}
    lista_cores = [cor_hex(valores[v]) for v in G.nodes]
    rotulos = {v: f"v{v + 1}\n{valores[v] or '-'}" for v in G.nodes}

    plt.figure(figsize=(max(6, n * 0.8), 3.2 if topologia == "caminho" else 6))
    nx.draw(G, pos, node_color=lista_cores, labels=rotulos, with_labels=True,
            node_size=900, font_size=8, edgecolors="black", width=1.6)
    plt.title(titulo)
    plt.axis("off")
    if arquivo:
        # bbox_inches no lugar de tight_layout: o layout circular tem Axes
        # que o tight_layout nao consegue ajustar e emite UserWarning.
        plt.savefig(arquivo, dpi=150, bbox_inches="tight")
        plt.close()
    else:
        plt.show(block=bloquear)


# ---------------------------------------------------------------------------
# Validacao independente (usada nos testes)
# ---------------------------------------------------------------------------

def coloracao_harmonica_valida(G: nx.Graph, cores) -> bool:
    """Verifica, do zero, se a coloracao completa dada e harmonica."""
    valores = cores if isinstance(cores, dict) else {v: cores[v] for v in G.nodes}
    if any(valores[v] == SEM_COR for v in G.nodes):
        return False
    # (a) proprio ate distancia 2
    for v in G.nodes:
        for u in nx.single_source_shortest_path_length(G, v, cutoff=2):
            if u != v and valores[u] == valores[v]:
                return False
    # (b) pares de cores unicos nas arestas
    pares = set()
    for u, v in G.edges:
        p = (min(valores[u], valores[v]), max(valores[u], valores[v]))
        if p in pares:
            return False
        pares.add(p)
    return True
