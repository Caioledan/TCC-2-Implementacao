"""Baterias de teste do JCH (Secao 5.4 do documento do TCC).

Varre sistematicamente o numero de vertices n para caminhos e ciclos,
determina chi_hg de cada instancia com o Minimax + poda Alfa-Beta e registra
as metricas de desempenho (nos expandidos, podas, tempo).

Exemplos:
    python experimentos.py --topologia ambas --n 3 12
    python experimentos.py --topologia caminho --n 3 14 --csv resultados.csv
    python experimentos.py --topologia ciclo --n 10 --detalhado
    python experimentos.py --topologia ciclo --n 10 --k 6      # so testa k=6
    python experimentos.py --topologia caminho --n 3 10 --simetria nao
"""

from __future__ import annotations

import argparse
import csv
import sys
import time

import jch


def _linha_separadora(larguras):
    return "-+-".join("-" * w for w in larguras)


def executar(topologias, n_min, n_max, k_fixo=None, usar_simetria="auto",
             usar_memo=True, ordenar=False, detalhado=False,
             tempo_limite=None, margem_memo=1, caminho_csv=None,
             processos=None):
    """Roda a bateria e devolve a lista de registros."""
    coluna_k = "chi_hg" if k_fixo is None else f"k={k_fixo}?"
    cabecalho = ["instancia", "n", coluna_k, "lim_inf", "lim_sup",
                 "nos", "podas", "acertos_memo", "segundos"]
    larguras = [10, 4, 7, 8, 8, 12, 10, 13, 10]
    if k_fixo is not None:
        print(f"Testando apenas k = {k_fixo}: a coluna '{coluna_k}' mostra "
              f"{k_fixo} se Alice vence e '-' se Bob vence.")
    print(" | ".join(c.ljust(w) for c, w in zip(cabecalho, larguras)))
    print(_linha_separadora(larguras))

    registros = []
    # O CSV e gravado a cada instancia, e nao so no fim: uma varredura longa
    # pode morrer por falta de memoria na instancia seguinte, e sem isso todo
    # o trabalho ja concluido se perde junto com o processo.
    for topologia in topologias:
        inicio_n = max(n_min, 3 if topologia == "ciclo" else 1)
        for n in range(inicio_n, n_max + 1):
            nome = jch.rotulo(topologia, n)
            inf, sup = jch.limites_teoricos(n)

            t0 = time.perf_counter()
            if k_fixo is not None:
                G = jch.construir(topologia, n)
                autos = jch.escolher_automorfismos(topologia, n, usar_simetria)
                ar = jch.automorfismos(topologia, n)
                if processos:
                    venceu, m = jch.alice_vence_paralelo(
                        G, k_fixo, autos=autos, autos_raiz=ar,
                        processos=processos, margem_memo=margem_memo,
                        verboso=detalhado)
                else:
                    venceu, m = jch.alice_vence(
                        G, k_fixo, autos=autos, usar_memo=usar_memo,
                        ordenar=ordenar, margem_memo=margem_memo,
                        autos_raiz=ar)
                historico = [m]
                k = k_fixo if venceu else None
            else:
                k, historico = jch.numero_cromatico_harmonico_de_jogo(
                    topologia, n, usar_simetria=usar_simetria,
                    usar_memo=usar_memo, ordenar=ordenar,
                    margem_memo=margem_memo, processos=processos,
                    verboso=detalhado)
            decorrido = time.perf_counter() - t0

            registro = {
                "instancia": nome,
                "n": n,
                coluna_k: k if k is not None else "-",
                "lim_inf": inf,
                "lim_sup": sup,
                "nos": sum(h["nos"] for h in historico),
                "podas": sum(h["podas"] for h in historico),
                "acertos_memo": sum(h["acertos_memo"] for h in historico),
                "segundos": round(decorrido, 4),
            }
            registros.append(registro)
            print(" | ".join(str(registro[c]).ljust(w)
                             for c, w in zip(cabecalho, larguras)), flush=True)
            if caminho_csv:
                salvar_csv(registros, caminho_csv, silencioso=True)

            if tempo_limite is not None and decorrido > tempo_limite:
                print(f"  (interrompendo {topologia}: {nome} levou "
                      f"{decorrido:.1f}s, acima do limite de {tempo_limite}s)")
                break
    return registros


def salvar_csv(registros, caminho_csv, silencioso=False):
    if not registros:
        return
    with open(caminho_csv, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(registros[0]))
        escritor.writeheader()
        escritor.writerows(registros)
    if not silencioso:
        print(f"\nResultados gravados em {caminho_csv}")


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Baterias de teste do Jogo de Coloracao Harmonica.")
    p.add_argument("--topologia", choices=["caminho", "ciclo", "ambas"],
                   default="ambas")
    p.add_argument("--n", nargs="+", type=int, default=[3, 10],
                   metavar=("N_MIN", "N_MAX"),
                   help="um valor (n unico) ou dois valores (intervalo)")
    p.add_argument("--k", type=int, default=None,
                   help="testa apenas este k em vez de procurar chi_hg")
    p.add_argument("--csv", default=None, help="arquivo CSV de saida")
    p.add_argument("--detalhado", action="store_true",
                   help="mostra o resultado de cada k testado")
    p.add_argument("--tempo-limite", type=float, default=None,
                   help="para a varredura quando uma instancia passar deste "
                        "tempo, em segundos")
    p.add_argument("--simetria", choices=["auto", "sim", "nao"], default="auto",
                   help="canonizacao por automorfismos do grafo; 'auto' liga "
                        "em ciclos e desliga em caminhos (padrao)")
    p.add_argument("--sem-memo", action="store_true",
                   help="desliga a memoizacao (tabela de transposicao)")
    p.add_argument("--ordenar", action="store_true",
                   help="liga a ordenacao heuristica de jogadas")
    p.add_argument("--processos", type=int, default=None, metavar="P",
                   help="distribui as jogadas iniciais em P processos. "
                        "CUIDADO: o pico de RAM fica ~P vezes maior, porque "
                        "cada processo monta a sua propria tabela de "
                        "transposicao. Ver a medicao em alice_vence_paralelo")
    p.add_argument("--margem-memo", type=int, default=1, metavar="M",
                   help="so memoiza estados com ao menos M vertices sem cor; "
                        "aumentar troca tempo por memoria (padrao: 1)")
    args = p.parse_args(argv)

    if len(args.n) == 1:
        n_min = n_max = args.n[0]
    elif len(args.n) == 2:
        n_min, n_max = args.n
    else:
        p.error("--n aceita um ou dois valores")

    topologias = (["caminho", "ciclo"] if args.topologia == "ambas"
                  else [args.topologia])

    registros = executar(
        topologias, n_min, n_max, k_fixo=args.k,
        usar_simetria={"auto": "auto", "sim": True, "nao": False}[args.simetria],
        usar_memo=not args.sem_memo,
        ordenar=args.ordenar, detalhado=args.detalhado,
        tempo_limite=args.tempo_limite, margem_memo=args.margem_memo,
        caminho_csv=args.csv, processos=args.processos)

    if args.csv:
        salvar_csv(registros, args.csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
