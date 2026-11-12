"""Prova que o modo --processos esta mesmo rodando em paralelo.

Nao basta ver varios processos na lista do sistema: eles poderiam estar
executando um de cada vez. A prova e que as JANELAS DE TEMPO das subarvores
se sobrepoem -- duas subarvores resolvidas por PIDs diferentes, ao mesmo
tempo, so pode ser execucao simultanea.

O script roda a mesma instancia em sequencial e em paralelo, confere que o
resultado e o mesmo e desenha a linha do tempo de cada processo.

Uso:
    python conferir_paralelismo.py                       # P_11, 4 processos
    python conferir_paralelismo.py --n 13 --processos 8
    python conferir_paralelismo.py --topologia ciclo --n 12 --k 7
"""

from __future__ import annotations

import argparse
import os
import sys
import time

import jch

LARGURA = 58          # colunas do diagrama de linha do tempo


def desenhar_linha_do_tempo(janelas, titulo: str) -> None:
    if not janelas:
        print("  (nenhuma subarvore executada)")
        return

    inicio = min(j[3] for j in janelas)
    fim = max(j[4] for j in janelas)
    span = max(fim - inicio, 1e-9)

    pids = sorted({j[2] for j in janelas})
    print(f"\n  {titulo}")
    print(f"  {len(pids)} processos distintos: {pids}")
    print(f"  {'subarvore':<12} {'pid':>7}  {'':<{LARGURA}} {'tempo':>8}")

    for v, c, pid, t0, t1, nos, venceu in sorted(janelas, key=lambda j: j[3]):
        ini = int((t0 - inicio) / span * LARGURA)
        larg = max(1, int((t1 - t0) / span * LARGURA))
        barra = " " * ini + "#" * min(larg, LARGURA - ini)
        print(f"  v{v + 1:<2} cor {c:<4} {pid:>7}  |{barra:<{LARGURA}}| "
              f"{t1 - t0:7.1f}s")

    # Sobreposicao: para cada par, quanto tempo os dois estiveram ativos juntos
    maior = 0.0
    simultaneos = 0
    for i, a in enumerate(janelas):
        for b in janelas[i + 1:]:
            if a[2] == b[2]:
                continue                      # mesmo processo, nao conta
            comum = min(a[4], b[4]) - max(a[3], b[3])
            if comum > 0:
                simultaneos += 1
                maior = max(maior, comum)
    print(f"\n  pares de subarvores que rodaram ao mesmo tempo em PIDs "
          f"diferentes: {simultaneos}")
    print(f"  maior sobreposicao observada: {maior:.2f}s")
    if simultaneos:
        print("  -> PARALELISMO CONFIRMADO")
    else:
        print("  -> NAO houve sobreposicao: esta rodando em serie")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Confere se o modo paralelo esta mesmo paralelo.")
    p.add_argument("--topologia", choices=["caminho", "ciclo"],
                   default="caminho")
    p.add_argument("--n", type=int, default=11)
    p.add_argument("--k", type=int, default=None,
                   help="por padrao usa chi_hg - 1, que e o caso em que TODAS "
                        "as subarvores precisam ser resolvidas")
    p.add_argument("--processos", type=int, default=4)
    args = p.parse_args(argv)

    G = jch.construir(args.topologia, args.n)
    autos = jch.escolher_automorfismos(args.topologia, args.n)
    ar = jch.automorfismos(args.topologia, args.n)
    rotulo = jch.rotulo(args.topologia, args.n)

    k = args.k
    if k is None:
        chg, _ = jch.numero_cromatico_harmonico_de_jogo(args.topologia, args.n)
        k = max(1, chg - 1)
        print(f"chi_hg({rotulo}) = {chg}; usando k = {k} (Bob vence, "
              f"todas as subarvores sao necessarias)")

    print(f"\nmaquina: {os.cpu_count()} nucleos | processo principal: "
          f"pid {os.getpid()}")

    print(f"\n=== {rotulo}, k = {k}, sequencial ===")
    t = time.perf_counter()
    seq, ms = jch.alice_vence(G, k, autos=autos, autos_raiz=ar)
    t_seq = time.perf_counter() - t
    print(f"  {'Alice' if seq else 'Bob'} vence | {t_seq:.1f}s | "
          f"{ms['nos']:,} nos | {ms['estados_memo']:,} entradas na memoria")

    print(f"\n=== {rotulo}, k = {k}, {args.processos} processos ===")
    t = time.perf_counter()
    par, mp = jch.alice_vence_paralelo(G, k, autos=autos, autos_raiz=ar,
                                       processos=args.processos)
    t_par = time.perf_counter() - t
    print(f"  {'Alice' if par else 'Bob'} vence | {t_par:.1f}s | "
          f"{mp['nos']:,} nos | {mp['estados_memo']:,} entradas somadas")

    if seq != par:
        print("\n*** ERRO: sequencial e paralelo discordaram! ***")
        return 1
    print("\n  resultados identicos nos dois modos.")

    desenhar_linha_do_tempo(mp["janelas"], "linha do tempo das subarvores")

    print(f"\n  tempo:   {t_seq / t_par:.2f}x "
          f"({'ganho' if t_par < t_seq else 'PERDA'} com paralelismo)")
    print(f"  memoria: {mp['estados_memo'] / max(ms['estados_memo'], 1):.1f}x "
          f"(as tabelas coexistem, entao somam)")
    print(f"  nos:     {mp['nos'] / ms['nos']:.1f}x "
          f"(trabalho duplicado entre as subarvores)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
