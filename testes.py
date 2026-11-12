"""Testes de corretude do motor do JCH.

A ideia e cruzar dois programas independentes:

  * `jch.py` -- motor otimizado (poda Alfa-Beta, memoizacao, reducao de
    simetria de cores e de automorfismos do grafo, ordenacao de jogadas);
  * `_ref_alice_vence` (abaixo) -- implementacao ingenua, escrita direto a
    partir do enunciado das regras, sem nenhuma otimizacao.

Se os dois concordam em todas as instancias pequenas, e forte evidencia de que
as otimizacoes do motor nao alteraram o valor do jogo.

Uso:
    python testes.py
"""

from __future__ import annotations

import sys

import networkx as nx

import jch


# ---------------------------------------------------------------------------
# Implementacao de referencia (propositalmente lenta e literal)
# ---------------------------------------------------------------------------

def _ref_jogadas(G, k, cor):
    """Jogadas legais relendo as regras (a) e (b) do zero a cada chamada."""
    pares = set()
    for u, v in G.edges:
        if cor[u] and cor[v]:
            pares.add((min(cor[u], cor[v]), max(cor[u], cor[v])))

    jogadas = []
    for v in G.nodes:
        if cor[v]:
            continue
        perto = [u for u in nx.single_source_shortest_path_length(G, v, cutoff=2)
                 if u != v]
        for c in range(1, k + 1):
            if any(cor[u] == c for u in perto):
                continue            # regra (a)
            novos = [(min(c, cor[u]), max(c, cor[u]))
                     for u in G[v] if cor[u]]
            if any(p in pares for p in novos):
                continue            # regra (b)
            jogadas.append((v, c))
    return jogadas


def _ref_alice_vence(G, k, cor, vez_de_alice):
    if all(cor[v] for v in G.nodes):
        return True
    jogadas = _ref_jogadas(G, k, cor)
    if not jogadas:
        return False                # sobrou vertice sem cor: Bob vence
    if vez_de_alice:
        for (v, c) in jogadas:
            cor[v] = c
            venceu = _ref_alice_vence(G, k, cor, False)
            cor[v] = 0
            if venceu:
                return True
        return False
    for (v, c) in jogadas:
        cor[v] = c
        venceu = _ref_alice_vence(G, k, cor, True)
        cor[v] = 0
        if not venceu:
            return False
    return True


def ref_chg(topologia, n, k_max=None):
    G = jch.construir(topologia, n)
    if k_max is None:
        k_max = jch.limites_teoricos(n)[1]
    for k in range(1, k_max + 1):
        if _ref_alice_vence(G, k, {v: 0 for v in G.nodes}, True):
            return k
    return None


# ---------------------------------------------------------------------------
# Testes
# ---------------------------------------------------------------------------

def teste_validador():
    """Casos da Figura 1 / Figura 4 do documento do TCC (ciclo C_6)."""
    C6 = jch.ciclo(6)

    # Direita da Figura 1: coloracao harmonica com 5 cores (v3 e v6 repetem a
    # cor, mas estao a distancia 3 e os 6 pares de arestas sao distintos).
    assert jch.coloracao_harmonica_valida(C6, [1, 2, 3, 4, 5, 3]) is True
    assert jch.coloracao_harmonica_valida(C6, [1, 2, 3, 1, 4, 5]) is True

    # Esquerda da Figura 1: propria, mas v2 e v6 tem a mesma cor a distancia 2
    # (via v1), fazendo v1v2 e v1v6 repetirem o par -- viola a regra (a).
    assert jch.coloracao_harmonica_valida(C6, [1, 2, 3, 4, 3, 2]) is False

    # Nao propria: v1 e v2 adjacentes com a mesma cor.
    assert jch.coloracao_harmonica_valida(C6, [1, 1, 2, 3, 4, 5]) is False

    # Viola SOMENTE a regra (b): em P_6, nada se repete a distancia <= 2, mas
    # as arestas v1v2 e v5v6 formam o mesmo par {1, 2}.
    P6 = jch.caminho(6)
    assert jch.coloracao_harmonica_valida(P6, [1, 2, 3, 4, 1, 2]) is False

    print("[ok] validador de coloracao harmonica")


def teste_pequenos_casos():
    """Valores que dao para conferir na mao."""
    esperado = {
        ("caminho", 1): 1,   # unico vertice
        ("caminho", 2): 2,   # v1 e v2 adjacentes
        ("caminho", 3): 3,   # v1, v2, v3 mutuamente a distancia <= 2
        ("ciclo", 3): 3,     # K_3
    }
    for (topologia, n), k in esperado.items():
        obtido, _ = jch.numero_cromatico_harmonico_de_jogo(topologia, n)
        assert obtido == k, f"{jch.rotulo(topologia, n)}: {obtido} != {k}"
        print(f"[ok] chi_hg({jch.rotulo(topologia, n)}) = {k}")


def teste_contra_referencia(n_max_caminho=7, n_max_ciclo=7):
    """Motor otimizado x forca bruta ingenua."""
    casos = [("caminho", n) for n in range(1, n_max_caminho + 1)]
    casos += [("ciclo", n) for n in range(3, n_max_ciclo + 1)]
    for topologia, n in casos:
        rapido, _ = jch.numero_cromatico_harmonico_de_jogo(topologia, n)
        lento = ref_chg(topologia, n)
        assert rapido == lento, \
            f"{jch.rotulo(topologia, n)}: motor={rapido} referencia={lento}"
        print(f"[ok] {jch.rotulo(topologia, n):<6} chi_hg = {rapido} "
              f"(confirmado pela forca bruta)")


def teste_otimizacoes_nao_mudam_resultado(n_max=7):
    """Ligar/desligar memo, simetria e ordenacao nao pode mudar o valor."""
    for topologia, n in [("caminho", 6), ("caminho", 7), ("ciclo", 6), ("ciclo", 7)]:
        base = None
        for simetria in (True, False):
            for memo in (True, False):
                for ordenar in (True, False):
                    k, _ = jch.numero_cromatico_harmonico_de_jogo(
                        topologia, n, usar_simetria=simetria,
                        usar_memo=memo, ordenar=ordenar)
                    if base is None:
                        base = k
                    assert k == base, (
                        f"{jch.rotulo(topologia, n)} divergiu com "
                        f"simetria={simetria} memo={memo} ordenar={ordenar}: "
                        f"{k} != {base}")
        print(f"[ok] {jch.rotulo(topologia, n):<6} estavel sob todas as "
              f"combinacoes de otimizacao (chi_hg = {base})")


def teste_partida_otima_produz_coloracao_valida(n=8):
    """Joga Alice x Bob otimos com k = chi_hg e confere a coloracao final."""
    for topologia in ("caminho", "ciclo"):
        k, _ = jch.numero_cromatico_harmonico_de_jogo(topologia, n)
        G = jch.construir(topologia, n)
        est = jch.EstadoJCH(G, k, jch.escolher_automorfismos(topologia, n))
        jogador = jch.ALICE
        while not est.completo():
            v, c, _ = jch.melhor_jogada(est, jogador)
            assert v is not None, "Alice deveria vencer com k = chi_hg"
            est.aplicar(v, c)
            jogador = jch.BOB if jogador == jch.ALICE else jch.ALICE
        assert jch.coloracao_harmonica_valida(G, est.cores), \
            f"{jch.rotulo(topologia, n)}: coloracao final nao e harmonica"
        print(f"[ok] {jch.rotulo(topologia, n):<6} partida otima com k={k} "
              f"termina em coloracao harmonica valida")


def teste_monotonicidade(n=7, folga=3):
    """Se Alice vence com k, espera-se que vença com k+1, k+2, ...

    Nao e um teorema provado para o JCH, por isso vale a pena checar
    empiricamente -- se falhasse, a busca por "o menor k" precisaria ser
    revista.
    """
    for topologia in ("caminho", "ciclo"):
        k, _ = jch.numero_cromatico_harmonico_de_jogo(topologia, n)
        G = jch.construir(topologia, n)
        autos = jch.escolher_automorfismos(topologia, n)
        for extra in range(1, folga + 1):
            venceu, _ = jch.alice_vence(G, k + extra, autos=autos)
            assert venceu, (f"{jch.rotulo(topologia, n)}: Alice vence com "
                            f"k={k} mas perde com k={k + extra}")
        print(f"[ok] {jch.rotulo(topologia, n):<6} monotono de k={k} "
              f"ate k={k + folga}")


def main():
    testes = [
        teste_validador,
        teste_pequenos_casos,
        teste_contra_referencia,
        teste_otimizacoes_nao_mudam_resultado,
        teste_partida_otima_produz_coloracao_valida,
        teste_monotonicidade,
    ]
    for t in testes:
        print(f"\n== {t.__name__}")
        t()
    print("\nTodos os testes passaram.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
