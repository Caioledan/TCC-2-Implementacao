"""Partida interativa do Jogo de Coloracao Harmonica.

Uma pessoa assume Alice ou Bob e o Minimax com poda Alfa-Beta joga o outro
lado de forma otima. E o equivalente, para o JCH, do `jogo.py` original.

Exemplos:
    python jogar.py --topologia ciclo --n 10 --k 5 --jogador Bob
    python jogar.py --topologia caminho --n 8 --jogador Alice
    python jogar.py --topologia ciclo --n 10 --k 5 --jogador Bob --grafico
    python jogar.py --topologia ciclo --n 10 --k 5 --jogador nenhum --grafico
"""

from __future__ import annotations

import argparse
import sys

import jch


def desenhar_texto(est: jch.EstadoJCH, topologia: str) -> None:
    """Mostra a coloracao atual no terminal ('.' = vertice sem cor)."""
    n = est.n
    nomes = [f"v{v + 1}" for v in range(n)]
    valores = [str(est.cores[v]) if est.cores[v] else "." for v in range(n)]
    largura = max(len(s) for s in nomes) + 1

    print("  " + "--".join(s.center(largura) for s in nomes)
          + ("--(volta a v1)" if topologia == "ciclo" else ""))
    print("  " + "  ".join(s.center(largura) for s in valores))


def jogada_humana(est, nome_jogador):
    """Le uma jogada do teclado ate que seja legal.

    `todas=True`: a pessoa pode usar qualquer uma das k cores. A reducao de
    simetria que so oferece "as cores usadas mais uma nova" vale para a busca,
    nao para quem esta jogando.
    """
    jogadas = set(est.jogadas_legais(todas=True))
    disponiveis = {}
    for (v, c) in sorted(jogadas):
        disponiveis.setdefault(v, []).append(c)

    print(f"  cores legais agora: "
          + "; ".join(f"v{v + 1}:{cs}" for v, cs in sorted(disponiveis.items())))
    while True:
        try:
            bruto = input(f"  {nome_jogador} - digite 'vertice cor' "
                          f"(ex.: 3 2), ou 'sair': ").strip()
        except EOFError:
            return None, None
        if bruto.lower() in {"sair", "q", "quit"}:
            return None, None
        partes = bruto.replace(",", " ").split()
        if len(partes) != 2 or not all(p.lstrip("v").isdigit() for p in partes):
            print("  entrada invalida: informe dois numeros, vertice e cor")
            continue
        v = int(partes[0].lstrip("v")) - 1     # o usuario digita v1..vn
        c = int(partes[1])
        if (v, c) not in jogadas:
            print(f"  jogada ilegal: v{v + 1} nao pode receber a cor {c}")
            continue
        return v, c


def jogar(topologia: str, n: int, k: int | None, lado_humano: str,
          grafico: bool) -> int:
    G = jch.construir(topologia, n)

    if k is None:
        print(f"Calculando chi_hg({jch.rotulo(topologia, n)})...")
        k, _ = jch.numero_cromatico_harmonico_de_jogo(topologia, n)
        if k is None:
            print("Nao foi encontrado nenhum k vencedor para Alice.")
            return 1
        print(f"chi_hg({jch.rotulo(topologia, n)}) = {k}; "
              f"jogando com k = {k} cores.\n")

    if grafico:
        # Tabuleiro clicavel: uma unica janela que fica aberta a partida
        # inteira (ver tabuleiro.py).
        from tabuleiro import TabuleiroJCH
        TabuleiroJCH(topologia, n, k, lado_humano).iniciar()
        return 0

    inf, sup = jch.limites_teoricos(n)
    print(f"{jch.rotulo(topologia, n)} com k = {k} cores "
          f"(limites teoricos: {inf} <= chi_hg <= {sup})")

    autos = jch.escolher_automorfismos(topologia, n)
    est = jch.EstadoJCH(G, k, autos)

    venceu_alice, metricas = jch.alice_vence(G, k, autos=autos)
    print(f"Com jogo otimo dos dois lados, "
          f"{'Alice' if venceu_alice else 'Bob'} vence "
          f"({metricas['nos']} nos, {metricas['segundos']:.2f}s).\n")

    jogador = jch.ALICE
    turno = 1
    while True:
        desenhar_texto(est, topologia)
        if est.completo():
            print("\nTodos os vertices coloridos: ALICE VENCE.")
            break
        bloqueado = est.vertice_bloqueado()
        if bloqueado >= 0:
            print(f"\nO vertice v{bloqueado + 1} nao pode receber nenhuma das "
                  f"{k} cores: BOB VENCE.")
            break

        nome = jch.NOME_JOGADOR[jogador]
        print(f"\nTurno {turno} - vez de {nome}")

        if lado_humano == nome:
            v, c = jogada_humana(est, nome)
            if v is None:
                print("Partida encerrada pelo jogador.")
                return 0
        else:
            v, c, valor = jch.melhor_jogada(est, jogador)
            if v is None:
                print("  (sem jogadas legais)")
                break
            print(f"  {nome} (IA) joga v{v + 1} com a cor {c} "
                  f"-- com jogo otimo daqui, "
                  f"{'Alice' if valor else 'Bob'} vence")

        est.aplicar(v, c)
        jogador = jch.BOB if jogador == jch.ALICE else jch.ALICE
        turno += 1

    print()
    desenhar_texto(est, topologia)
    if est.completo():
        ok = jch.coloracao_harmonica_valida(G, est.cores)
        print(f"\nColoracao final e harmonica? {'sim' if ok else 'NAO'}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Partida interativa do Jogo de Coloracao Harmonica.")
    p.add_argument("--topologia", choices=["caminho", "ciclo"], default="ciclo")
    p.add_argument("--n", type=int, default=10, help="numero de vertices")
    p.add_argument("--k", type=int, default=None,
                   help="numero de cores (padrao: calcula chi_hg antes)")
    p.add_argument("--jogador", choices=["Alice", "Bob", "nenhum"],
                   default="Alice", help="lado controlado por voce")
    p.add_argument("--grafico", action="store_true",
                   help="joga num tabuleiro clicavel em vez do terminal")
    args = p.parse_args(argv)
    return jogar(args.topologia, args.n, args.k, args.jogador, args.grafico)


if __name__ == "__main__":
    sys.exit(main())
