"""Tabuleiro interativo do Jogo de Coloracao Harmonica.

Uma unica janela do matplotlib que fica aberta a partida inteira. A pessoa
clica num vertice, clica numa cor, e a IA responde na hora -- sem fechar e
reabrir janela a cada jogada.

Nao e executado diretamente: `jogar.py --grafico` instancia esta classe.

Interacao:
  * clique num vertice nao colorido  -> seleciona (borda laranja);
    a paleta destaca em verde as cores legais para ele e apaga as ilegais;
  * clique numa cor legal            -> aplica a jogada; a IA responde;
  * teclas 1-9                       -> atalho para as nove primeiras cores;
  * Esc                              -> desmarca o vertice;
  * q                                -> fecha a janela;
  * modo --jogador nenhum            -> espaco ou clique avanca uma jogada
                                        da IA (bom para demonstrar).
"""

from __future__ import annotations

import math

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

import jch

# Geometria do desenho. O eixo x vai sempre de 0 a 1; o eixo y vai de 0 a
# `altura`, que muda conforme a topologia -- um ciclo precisa de uma caixa
# quadrada, um caminho cabe numa faixa baixa e larga. As demais chaves sao as
# alturas de cada elemento dentro dessa caixa.
_LAYOUT = {
    "ciclo": dict(altura=1.00, y_titulo=0.975, y_sub=0.930, y_grafo=0.565,
                  y_msg=0.225, y_paleta=0.105, y_ajuda=0.020, raio_ciclo=0.245),
    "caminho": dict(altura=0.56, y_titulo=0.545, y_sub=0.500, y_grafo=0.395,
                    y_msg=0.280, y_paleta=0.145, y_ajuda=0.020, raio_ciclo=0.0),
}
_X_MARGEM = 0.08      # margem lateral do layout em linha


class TabuleiroJCH:
    """Partida do JCH jogada dentro de uma figura do matplotlib."""

    def __init__(self, topologia: str, n: int, k: int,
                 lado_humano: str = "Bob"):
        self.topologia = topologia
        self.n = n
        self.k = k
        self.lado_humano = lado_humano

        self.G = jch.construir(topologia, n)
        self.autos = jch.escolher_automorfismos(topologia, n)
        self.est = jch.EstadoJCH(self.G, k, self.autos)

        self.jogador = jch.ALICE          # Alice sempre comeca
        self.turno = 1
        self.selecionado: int | None = None
        self.mensagem = ""
        self.fim: str | None = None       # texto do resultado quando acabar

        self.lay = _LAYOUT[topologia]
        self.pos = self._posicoes()
        self.raio = self._raio()
        self.swatches: dict[int, tuple[float, float, float, float]] = {}

        largura = 9.0
        self.fig, self.ax = plt.subplots(
            figsize=(largura, largura * self.lay["altura"] + 0.4))
        self.fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.99)
        try:
            self.fig.canvas.manager.set_window_title(
                f"JCH — {jch.rotulo(topologia, n)} com k={k}")
        except AttributeError:
            pass                          # backend sem gerenciador de janela
        self.fig.canvas.mpl_connect("button_press_event", self._ao_clicar)
        self.fig.canvas.mpl_connect("key_press_event", self._ao_teclar)

    # -- geometria ----------------------------------------------------------

    def _posicoes(self) -> list[tuple[float, float]]:
        n, yg = self.n, self.lay["y_grafo"]
        if self.topologia == "ciclo":
            r = self.lay["raio_ciclo"]
            # v1 no topo, demais em sentido anti-horario
            return [(0.5 + r * math.cos(math.pi / 2 + 2 * math.pi * i / n),
                     yg + r * math.sin(math.pi / 2 + 2 * math.pi * i / n))
                    for i in range(n)]
        if n == 1:
            return [(0.5, yg)]
        passo = (1 - 2 * _X_MARGEM) / (n - 1)
        return [(_X_MARGEM + passo * i, yg) for i in range(n)]

    def _raio(self) -> float:
        if self.topologia == "ciclo":
            return min(0.046, 0.8 * math.pi * self.lay["raio_ciclo"] / max(self.n, 3))
        return min(0.046, 0.40 / max(self.n, 2))

    # -- desenho ------------------------------------------------------------

    def _desenhar(self) -> None:
        ax = self.ax
        ax.clear()
        ax.set_xlim(0, 1)
        ax.set_ylim(0, self.lay["altura"])
        ax.set_aspect("equal")
        ax.axis("off")

        for u, v in self.G.edges:
            (x1, y1), (x2, y2) = self.pos[u], self.pos[v]
            ax.plot([x1, x2], [y1, y2], color="#555555", lw=1.4, zorder=1)

        tam_rotulo = max(6, min(10, 110 / self.n))
        for v in range(self.n):
            x, y = self.pos[v]
            cor = self.est.cores[v]
            if v == self.selecionado:
                borda, lw = "#ff6600", 3.0
            else:
                borda, lw = "black", 1.2
            ax.add_patch(Circle((x, y), self.raio, facecolor=jch.cor_hex(cor),
                                edgecolor=borda, lw=lw, zorder=2))
            ax.text(x, y, str(v + 1), ha="center", va="center", zorder=3,
                    fontsize=tam_rotulo,
                    color="white" if cor else "#333333")

        self._desenhar_paleta()
        self._desenhar_textos()
        self.fig.canvas.draw_idle()

    def _desenhar_paleta(self) -> None:
        ax = self.ax
        legais: set[int] = set()
        if self.selecionado is not None and not self.fim:
            legais = set(self.est.cores_legais(self.selecionado, todas=True))

        lado = min(0.075, 0.80 / self.k)
        vao = lado * 0.25
        total = self.k * lado + (self.k - 1) * vao
        x0 = (1 - total) / 2

        self.swatches = {}
        for i in range(self.k):
            c = i + 1
            x = x0 + i * (lado + vao)
            if self.selecionado is None or self.fim:
                borda, lw, alpha = "#999999", 1.0, 1.0      # estado neutro
            elif c in legais:
                borda, lw, alpha = "#00aa00", 2.6, 1.0      # jogada permitida
            else:
                borda, lw, alpha = "#cccccc", 0.8, 0.22     # apagada
            ax.add_patch(Rectangle((x, self.lay["y_paleta"]), lado, lado, zorder=2,
                                   facecolor=jch.cor_hex(c), edgecolor=borda,
                                   lw=lw, alpha=alpha))
            ax.text(x + lado / 2, self.lay["y_paleta"] + lado / 2, str(c), zorder=3,
                    ha="center", va="center", color="white", fontsize=9,
                    alpha=alpha)
            self.swatches[c] = (x, self.lay["y_paleta"], lado, lado)

    def _desenhar_textos(self) -> None:
        ax = self.ax
        ax.text(0.5, self.lay["y_titulo"],
                f"{jch.rotulo(self.topologia, self.n)}    k = {self.k} cores",
                ha="center", va="top", fontsize=12, weight="bold")

        if self.fim:
            subtitulo, cor = self.fim, "#aa0000"
        else:
            nome = jch.NOME_JOGADOR[self.jogador]
            quem = "você" if nome == self.lado_humano else "IA"
            subtitulo, cor = f"Turno {self.turno} — vez de {nome} ({quem})", "black"
        ax.text(0.5, self.lay["y_sub"], subtitulo, ha="center", va="top",
                fontsize=11, color=cor)

        if self.mensagem:
            ax.text(0.5, self.lay["y_msg"], self.mensagem, ha="center", va="center",
                    fontsize=10, color="#333366")

        if self.lado_humano == "nenhum":
            ajuda = "espaço ou clique = próxima jogada da IA    |    q = sair"
        else:
            ajuda = ("clique num vértice, depois numa cor    |    "
                     "teclas 1-9 = cor    |    Esc = desmarcar    |    q = sair")
        ax.text(0.5, self.lay["y_ajuda"], ajuda, ha="center", va="bottom",
                fontsize=8, color="#666666")

    # -- regras da partida --------------------------------------------------

    def _verificar_fim(self) -> bool:
        if self.fim:
            return True
        if self.est.completo():
            valida = jch.coloracao_harmonica_valida(self.G, self.est.cores)
            self.fim = "Todos os vértices coloridos: ALICE VENCE."
            if not valida:                       # nunca deve acontecer
                self.fim += "  (ERRO: coloração final não é harmônica!)"
            return True
        travado = self.est.vertice_bloqueado()
        if travado >= 0:
            self.fim = (f"v{travado + 1} não pode receber nenhuma das "
                        f"{self.k} cores: BOB VENCE.")
            return True
        return False

    def _jogar(self, v: int, c: int) -> str:
        nome = jch.NOME_JOGADOR[self.jogador]
        self.est.aplicar(v, c)
        print(f"Turno {self.turno}: {nome} -> v{v + 1} = cor {c}")
        self.selecionado = None
        self.jogador = jch.BOB if self.jogador == jch.ALICE else jch.ALICE
        self.turno += 1
        return nome

    def _turno_ia(self) -> None:
        if self._verificar_fim():
            self._desenhar()
            return

        self.mensagem = "IA pensando..."
        self._desenhar()
        self.fig.canvas.flush_events()

        v, c, valor = jch.melhor_jogada(self.est, self.jogador)
        if v is None:                            # sem jogada legal
            self._verificar_fim()
            self.fim = self.fim or "Sem jogadas legais: BOB VENCE."
            self._desenhar()
            return

        nome = self._jogar(v, c)
        vencedor = "Alice" if valor else "Bob"
        self.mensagem = (f"{nome} (IA) jogou v{v + 1} com a cor {c} — "
                         f"com jogo ótimo daqui, {vencedor} vence")
        self._verificar_fim()
        self._desenhar()

    def _avancar_ia(self) -> None:
        """Deixa a IA jogar enquanto não for a vez da pessoa."""
        if self.lado_humano == "nenhum":
            return                               # avanca sob comando
        while not self.fim and jch.NOME_JOGADOR[self.jogador] != self.lado_humano:
            self._turno_ia()

    # -- interacao ----------------------------------------------------------

    def _selecionar(self, v: int) -> None:
        if self.est.cores[v] != jch.SEM_COR:
            self.selecionado = None
            self.mensagem = f"v{v + 1} já está colorido."
        else:
            self.selecionado = v
            legais = self.est.cores_legais(v, todas=True)
            if legais:
                self.mensagem = (f"v{v + 1} selecionado — cores legais: "
                                 + ", ".join(map(str, legais)))
            else:
                self.mensagem = f"v{v + 1} não aceita nenhuma cor."
        self._desenhar()

    def _tentar_cor(self, c: int) -> None:
        if self.selecionado is None:
            self.mensagem = "Clique num vértice antes de escolher a cor."
            self._desenhar()
            return
        v = self.selecionado
        if c not in self.est.cores_legais(v, todas=True):
            self.mensagem = f"Jogada ilegal: v{v + 1} não pode receber a cor {c}."
            self._desenhar()
            return

        self._jogar(v, c)
        self.mensagem = f"Você jogou v{v + 1} com a cor {c}."
        if self._verificar_fim():
            self._desenhar()
            return
        self._desenhar()
        self.fig.canvas.flush_events()
        self._avancar_ia()
        self._desenhar()

    def _ao_clicar(self, evento) -> None:
        if evento.inaxes is not self.ax or evento.xdata is None or self.fim:
            return
        if self.lado_humano == "nenhum":
            self._turno_ia()
            return
        if jch.NOME_JOGADOR[self.jogador] != self.lado_humano:
            return                               # não é a sua vez

        x, y = evento.xdata, evento.ydata
        for v in range(self.n):
            px, py = self.pos[v]
            if (x - px) ** 2 + (y - py) ** 2 <= self.raio ** 2:
                self._selecionar(v)
                return
        for c, (sx, sy, larg, alt) in self.swatches.items():
            if sx <= x <= sx + larg and sy <= y <= sy + alt:
                self._tentar_cor(c)
                return

    def _ao_teclar(self, evento) -> None:
        tecla = evento.key
        if tecla == "q":
            plt.close(self.fig)
            return
        if tecla == "escape":
            self.selecionado = None
            self.mensagem = ""
            self._desenhar()
            return
        if self.fim:
            return
        if self.lado_humano == "nenhum":
            if tecla == " ":
                self._turno_ia()
            return
        if jch.NOME_JOGADOR[self.jogador] != self.lado_humano:
            return
        if tecla and tecla.isdigit() and 1 <= int(tecla) <= min(self.k, 9):
            self._tentar_cor(int(tecla))

    # -- entrada ------------------------------------------------------------

    def iniciar(self) -> None:
        inf, sup = jch.limites_teoricos(self.n)
        venceu, m = jch.alice_vence(self.G, self.k, autos=self.autos)
        print(f"{jch.rotulo(self.topologia, self.n)} com k = {self.k} cores "
              f"(limites teoricos: {inf} <= chi_hg <= {sup})")
        print(f"Com jogo otimo dos dois lados, "
              f"{'Alice' if venceu else 'Bob'} vence "
              f"({m['nos']} nos, {m['segundos']:.2f}s).\n")
        self.mensagem = (f"Com jogo ótimo dos dois lados, "
                         f"{'Alice' if venceu else 'Bob'} vence.")

        self._verificar_fim()
        self._avancar_ia()
        self._desenhar()
        plt.show()
