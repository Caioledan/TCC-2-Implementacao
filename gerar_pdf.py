"""Gera DOCUMENTACAO.pdf a partir de DOCUMENTACAO.md.

Conversor de Markdown para PDF feito sob medida para este projeto: cobre
exatamente os recursos usados na documentacao (titulos, paragrafos, listas,
tabelas, blocos de codigo, citacoes e linhas horizontais) e nada alem disso.

Nao depende de pandoc nem de LaTeX -- so de reportlab, mais as fontes DejaVu
que ja vem com o matplotlib. As DejaVu sao necessarias porque as fontes
embutidas do reportlab nao tem os simbolos usados no texto (setas, <=, ~=,
tetos e pisos), que sairiam como quadrados pretos.

Uso:
    python gerar_pdf.py                       # DOCUMENTACAO.md -> DOCUMENTACAO.pdf
    python gerar_pdf.py README.md saida.pdf
"""

from __future__ import annotations

import html
import os
import re
import sys

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (HRFlowable, KeepTogether, PageBreak,
                                Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

MARGEM = 2 * cm
LARGURA_UTIL = A4[0] - 2 * MARGEM

AZUL = colors.HexColor("#1f4e79")
AZUL_CLARO = colors.HexColor("#2e6da4")
CINZA_FUNDO = colors.HexColor("#f6f8fa")
CINZA_BORDA = colors.HexColor("#d8dee4")
CINZA_TEXTO = colors.HexColor("#555555")


# ---------------------------------------------------------------------------
# Fontes
# ---------------------------------------------------------------------------

def registrar_fontes() -> None:
    pasta = os.path.join(os.path.dirname(matplotlib.__file__),
                         "mpl-data", "fonts", "ttf")
    arquivos = {
        "Doc": "DejaVuSans.ttf",
        "Doc-Bold": "DejaVuSans-Bold.ttf",
        "Doc-Italic": "DejaVuSans-Oblique.ttf",
        "Doc-BoldItalic": "DejaVuSans-BoldOblique.ttf",
        "Mono": "DejaVuSansMono.ttf",
        "Mono-Bold": "DejaVuSansMono-Bold.ttf",
    }
    for nome, arquivo in arquivos.items():
        caminho = os.path.join(pasta, arquivo)
        if not os.path.exists(caminho):
            raise FileNotFoundError(f"fonte nao encontrada: {caminho}")
        pdfmetrics.registerFont(TTFont(nome, caminho))
    pdfmetrics.registerFontFamily("Doc", normal="Doc", bold="Doc-Bold",
                                  italic="Doc-Italic",
                                  boldItalic="Doc-BoldItalic")
    pdfmetrics.registerFontFamily("Mono", normal="Mono", bold="Mono-Bold",
                                  italic="Mono", boldItalic="Mono-Bold")


# ---------------------------------------------------------------------------
# Estilos
# ---------------------------------------------------------------------------

def montar_estilos() -> dict[str, ParagraphStyle]:
    base = dict(fontName="Doc", fontSize=9.5, leading=13.5)
    return {
        "h1": ParagraphStyle("h1", fontName="Doc-Bold", fontSize=19, leading=24,
                             spaceAfter=16, textColor=colors.HexColor("#15293d")),
        "h2": ParagraphStyle("h2", fontName="Doc-Bold", fontSize=14, leading=18,
                             spaceBefore=20, spaceAfter=9, textColor=AZUL),
        "h3": ParagraphStyle("h3", fontName="Doc-Bold", fontSize=11, leading=15,
                             spaceBefore=13, spaceAfter=5, textColor=AZUL_CLARO),
        "h4": ParagraphStyle("h4", fontName="Doc-Bold", fontSize=10, leading=14,
                             spaceBefore=10, spaceAfter=4),
        "p": ParagraphStyle("p", alignment=TA_JUSTIFY, spaceAfter=7, **base),
        "item": ParagraphStyle("item", alignment=TA_JUSTIFY, spaceAfter=4,
                               leftIndent=14, bulletIndent=3, **base),
        "citacao": ParagraphStyle("citacao", fontName="Doc-Italic", fontSize=9,
                                  leading=13, leftIndent=12, rightIndent=8,
                                  spaceBefore=4, spaceAfter=8,
                                  textColor=colors.HexColor("#444444"),
                                  borderPadding=(0, 0, 0, 8)),
        "codigo": ParagraphStyle("codigo", fontName="Mono", fontSize=8.5,
                                 leading=11.5, textColor=colors.HexColor("#222222")),
        "celula": ParagraphStyle("celula", fontName="Doc", fontSize=8.3,
                                 leading=11),
        "celula_cab": ParagraphStyle("celula_cab", fontName="Doc-Bold",
                                     fontSize=8.3, leading=11,
                                     textColor=colors.white),
    }


# ---------------------------------------------------------------------------
# Markdown inline -> marcacao do reportlab
# ---------------------------------------------------------------------------

def inline(texto: str) -> str:
    """Converte negrito, italico, codigo e links de uma linha de Markdown.

    O codigo entre crases sai de cena primeiro, trocado por marcadores, e so
    volta no fim. Isso resolve os dois sentidos do aninhamento de uma vez:
    Markdown dentro de codigo nao e interpretado, e construcoes que ENVOLVEM
    codigo -- **`k` menor que x** ou [Referencia de `jch.py`](#secao) --
    continuam inteiras quando os regex passam, em vez de ficarem partidas em
    pedacos que nenhum padrao casaria.
    """
    guardados: list[str] = []

    def guardar(m):
        guardados.append(m.group(1))
        return f"\x00{len(guardados) - 1}\x00"

    texto = re.sub(r"`([^`]+)`", guardar, texto)

    texto = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", texto)   # link vira texto
    texto = html.escape(texto)                               # marcadores passam
    texto = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", texto)
    texto = re.sub(r"(?<![*\w])\*([^*]+)\*(?![*\w])", r"<i>\1</i>", texto)

    def restaurar(m):
        codigo = html.escape(guardados[int(m.group(1))])
        return (f'<font face="Mono" size="8.5" color="#9a2c2c">'
                f'{codigo}</font>')

    return re.sub(r"\x00(\d+)\x00", restaurar, texto)


# ---------------------------------------------------------------------------
# Parser de blocos
# ---------------------------------------------------------------------------

_RE_TITULO = re.compile(r"^(#{1,4}) +(.*)$")
_RE_SEPARADOR = re.compile(r"^\|[\s:|-]+\|$")
_RE_ITEM = re.compile(r"^\s*(?:[-*]|\d+\.) +(.*)$")
_RE_ITEM_NUM = re.compile(r"^\s*\d+\. +")


def parsear(texto: str) -> list[tuple[str, object]]:
    linhas = texto.replace("\r\n", "\n").split("\n")
    blocos: list[tuple[str, object]] = []
    i = 0
    while i < len(linhas):
        linha = linhas[i]

        if linha.lstrip().startswith("```"):                  # bloco de codigo
            # A cerca pode vir indentada quando o bloco esta dentro de um item
            # de lista; nesse caso o corpo e desindentado pela mesma margem.
            margem = len(linha) - len(linha.lstrip())
            i += 1
            corpo = []
            while i < len(linhas) and not linhas[i].lstrip().startswith("```"):
                corpo.append(linhas[i][margem:] if linha[:margem].isspace()
                             or margem == 0 else linhas[i].lstrip())
                i += 1
            i += 1
            blocos.append(("codigo", "\n".join(corpo)))
            continue

        m = _RE_TITULO.match(linha)
        if m:
            blocos.append((f"h{len(m.group(1))}", m.group(2)))
            i += 1
            continue

        if linha.strip() in ("---", "***", "___"):
            blocos.append(("hr", ""))
            i += 1
            continue

        if (linha.startswith("|") and i + 1 < len(linhas)
                and _RE_SEPARADOR.match(linhas[i + 1].strip())):
            cru = []
            while i < len(linhas) and linhas[i].strip().startswith("|"):
                cru.append(linhas[i])
                i += 1
            blocos.append(("tabela", cru))
            continue

        if linha.startswith(">"):
            citacao = []
            while i < len(linhas) and linhas[i].startswith(">"):
                citacao.append(linhas[i].lstrip("> ").rstrip())
                i += 1
            blocos.append(("citacao", " ".join(c for c in citacao if c)))
            continue

        if _RE_ITEM.match(linha):
            ordenada = bool(_RE_ITEM_NUM.match(linha))
            itens: list[str] = []
            while i < len(linhas):
                m = _RE_ITEM.match(linhas[i])
                if m:
                    itens.append(m.group(1))
                elif linhas[i].lstrip().startswith("```"):
                    break        # bloco de codigo indentado encerra a lista
                elif (linhas[i].startswith("  ") and linhas[i].strip()
                      and itens):
                    itens[-1] += " " + linhas[i].strip()      # continuacao
                else:
                    break
                i += 1
            blocos.append(("lista_num" if ordenada else "lista", itens))
            continue

        if not linha.strip():
            i += 1
            continue

        paragrafo = []                                        # paragrafo comum
        while (i < len(linhas) and linhas[i].strip()
               and not linhas[i].startswith(("#", "|", ">", "```"))
               and not _RE_ITEM.match(linhas[i])
               and linhas[i].strip() not in ("---", "***", "___")):
            paragrafo.append(linhas[i].strip())
            i += 1
        blocos.append(("p", " ".join(paragrafo)))
    return blocos


# ---------------------------------------------------------------------------
# Blocos -> flowables
# ---------------------------------------------------------------------------

_RECHEIO_CELULA = 12       # padding esquerdo + direito definido no TableStyle
_FOLGA = 1.04              # margem de seguranca sobre a medicao


def _medir(celula: str, negrito: bool) -> tuple[float, float]:
    """(largura da maior palavra, largura total) da celula, em pontos.

    Mede com a fonte de verdade de cada trecho em vez de estimar por numero de
    caracteres: o codigo entre crases sai em DejaVuSansMono, bem mais larga que
    a DejaVuSans do texto comum, e subestimar isso espreme a coluna a ponto de
    o reportlab partir palavras no meio ("--topologi/a").
    """
    maior = total = 0.0
    for parte in re.split(r"(`[^`]+`)", celula):
        if parte.startswith("`") and parte.endswith("`") and len(parte) > 2:
            fonte, tamanho, conteudo = "Mono", 8.5, parte[1:-1]
        else:
            fonte = "Doc-Bold" if negrito or "**" in parte else "Doc"
            tamanho, conteudo = 8.3, re.sub(r"\*", "", parte)
        total += pdfmetrics.stringWidth(conteudo, fonte, tamanho)
        for palavra in conteudo.split():
            maior = max(maior, pdfmetrics.stringWidth(palavra, fonte, tamanho))
    return maior, total


def calcular_larguras(linhas: list[list[str]], n_colunas: int) -> list[float]:
    """Reparte a largura da pagina entre as colunas da tabela.

    Proporcional ao conteudo, mas nenhuma coluna pode ficar mais estreita que
    a sua maior PALAVRA -- o reportlab quebra onde couber, inclusive no meio
    de uma palavra. As colunas que batem no minimo sao fixadas e a sobra e
    redistribuida entre as demais.
    """
    minimos, pesos = [], []
    for c in range(n_colunas):
        medidas = [_medir(linha[c], negrito=(n == 0))
                   for n, linha in enumerate(linhas)]
        minimos.append(max(m for m, _ in medidas) * _FOLGA + _RECHEIO_CELULA)
        pesos.append(max(max(t for _, t in medidas), 1.0))

    if sum(minimos) >= LARGURA_UTIL:           # nem os minimos cabem
        fator = LARGURA_UTIL / sum(minimos)
        return [m * fator for m in minimos]

    larguras = [None] * n_colunas
    while True:
        livres = [c for c in range(n_colunas) if larguras[c] is None]
        disponivel = LARGURA_UTIL - sum(w for w in larguras if w is not None)
        peso_livre = sum(pesos[c] for c in livres)
        estourou = False
        for c in livres:
            if disponivel * pesos[c] / peso_livre < minimos[c]:
                larguras[c] = minimos[c]       # fixa no minimo
                estourou = True
        if not estourou:
            for c in livres:
                larguras[c] = disponivel * pesos[c] / peso_livre
            return larguras


def construir_tabela(cru: list[str], est: dict) -> Table:
    linhas = []
    for n, bruta in enumerate(cru):
        if n == 1:                                   # linha de separacao
            continue
        celulas = [c.strip() for c in bruta.strip().strip("|").split("|")]
        linhas.append(celulas)

    n_colunas = max(len(l) for l in linhas)
    for l in linhas:
        l.extend([""] * (n_colunas - len(l)))

    larguras = calcular_larguras(linhas, n_colunas)

    dados = [[Paragraph(inline(c), est["celula_cab" if n == 0 else "celula"])
              for c in linha] for n, linha in enumerate(linhas)]

    tabela = Table(dados, colWidths=larguras, repeatRows=1, hAlign="LEFT")
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CINZA_FUNDO]),
        ("GRID", (0, 0), (-1, -1), 0.4, CINZA_BORDA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return tabela


def construir_codigo(texto: str, est: dict) -> Table:
    caixa = Table([[Preformatted(texto, est["codigo"])]],
                  colWidths=[LARGURA_UTIL], hAlign="LEFT")
    caixa.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CINZA_FUNDO),
        ("BOX", (0, 0), (-1, -1), 0.5, CINZA_BORDA),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return caixa


def construir(blocos, est) -> list:
    saida = []
    for tipo, conteudo in blocos:
        if tipo in ("h1", "h2", "h3", "h4"):
            par = Paragraph(inline(conteudo), est[tipo])
            par.nivel_titulo = int(tipo[1])          # usado para os marcadores
            saida.append(par)
        elif tipo == "p":
            saida.append(Paragraph(inline(conteudo), est["p"]))
        elif tipo == "lista":
            for item in conteudo:
                saida.append(Paragraph(inline(item), est["item"],
                                       bulletText="•"))
            saida.append(Spacer(1, 4))
        elif tipo == "lista_num":
            for n, item in enumerate(conteudo, start=1):
                saida.append(Paragraph(inline(item), est["item"],
                                       bulletText=f"{n}."))
            saida.append(Spacer(1, 4))
        elif tipo == "citacao":
            saida.append(Paragraph(inline(conteudo), est["citacao"]))
        elif tipo == "codigo":
            saida.append(KeepTogether(construir_codigo(conteudo, est)))
            saida.append(Spacer(1, 8))
        elif tipo == "tabela":
            tabela = construir_tabela(conteudo, est)
            # tabela curta nao deve ser partida entre duas paginas; as longas
            # podem quebrar a vontade, porque repeatRows repete o cabecalho
            saida.append(KeepTogether(tabela) if len(conteudo) <= 11 else tabela)
            saida.append(Spacer(1, 10))
        elif tipo == "hr":
            saida.append(Spacer(1, 4))
            saida.append(HRFlowable(width="100%", thickness=0.6,
                                    color=CINZA_BORDA))
            saida.append(Spacer(1, 6))
    return saida


# ---------------------------------------------------------------------------
# Documento
# ---------------------------------------------------------------------------

class Documento(SimpleDocTemplate):
    """SimpleDocTemplate que transforma os titulos em marcadores do PDF."""

    def __init__(self, *args, rodape_texto="", **kwargs):
        super().__init__(*args, **kwargs)
        self.rodape_texto = rodape_texto
        self._seq = 0

    def afterFlowable(self, flowable):
        nivel = getattr(flowable, "nivel_titulo", None)
        if nivel is None:
            return
        self._seq += 1
        chave = f"secao{self._seq}"
        self.canv.bookmarkPage(chave)
        self.canv.addOutlineEntry(flowable.getPlainText(), chave,
                                  level=nivel - 1, closed=(nivel > 1))

    def decorar(self, canv, _doc):
        canv.saveState()
        canv.setFont("Doc", 7.5)
        canv.setFillColor(CINZA_TEXTO)
        canv.drawString(MARGEM, 1.15 * cm, self.rodape_texto)
        canv.drawRightString(A4[0] - MARGEM, 1.15 * cm,
                             str(canv.getPageNumber()))
        canv.setStrokeColor(CINZA_BORDA)
        canv.line(MARGEM, 1.5 * cm, A4[0] - MARGEM, 1.5 * cm)
        canv.restoreState()


def gerar(entrada: str, saida: str) -> None:
    registrar_fontes()
    est = montar_estilos()
    with open(entrada, encoding="utf-8") as f:
        blocos = parsear(f.read())

    titulo = next((c for t, c in blocos if t == "h1"), os.path.basename(entrada))
    doc = Documento(saida, pagesize=A4,
                    leftMargin=MARGEM, rightMargin=MARGEM,
                    topMargin=MARGEM, bottomMargin=2.2 * cm,
                    title=titulo, author="Caio Lemos Dantas",
                    subject="TCC — Jogo de Coloração Harmônica",
                    rodape_texto=titulo)
    doc.build(construir(blocos, est),
              onFirstPage=doc.decorar, onLaterPages=doc.decorar)

    tamanho = os.path.getsize(saida)
    print(f"{saida} gerado ({tamanho / 1024:.0f} KB, "
          f"{len(blocos)} blocos de Markdown)")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    entrada = argv[0] if argv else "DOCUMENTACAO.md"
    saida = argv[1] if len(argv) > 1 else os.path.splitext(entrada)[0] + ".pdf"
    if not os.path.exists(entrada):
        print(f"arquivo nao encontrado: {entrada}", file=sys.stderr)
        return 1
    gerar(entrada, saida)
    return 0


if __name__ == "__main__":
    sys.exit(main())
