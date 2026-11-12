# Jogo de Coloração Harmônica em caminhos e ciclos

Resolvedor exato para o Jogo de Coloração Harmônica (JCH), implementado para o
Trabalho de Conclusão de Curso de Caio Lemos Dantas — Ciência da Computação,
UFC Campus Russas.

**O problema.** Alice e Bob alternam turnos colorindo vértices de um grafo.
Cada jogada precisa manter a coloração *harmônica*: nenhum vértice a distância
≤ 2 pode repetir a cor, e nenhum par de cores pode aparecer em duas arestas.
Alice vence se o grafo for inteiramente colorido; Bob vence se algum vértice
travar. O **número cromático harmônico do jogo** `χ_hg(G)` é o menor número de
cores para o qual Alice tem estratégia vencedora.

Os valores exatos de `χ_hg(P_n)` e `χ_hg(C_n)` eram desconhecidos — Sales *et
al.* (2024) estabeleceram apenas cotas. Este programa os determina por busca
adversarial exaustiva.

---

## Resultados

| n | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **χ_hg(P_n)** | 3 | 3 | 4 | 4 | 5 | 5 | 6 | 6 | 7 | 7 | 7 | 8 | 8 | 8 | — |
| **χ_hg(C_n)** | 3 | 4 | 5 | 5 | 5 | 6 | 6 | 7 | 7 | 7 | 8 | 8 | 9 | 9 | 9 |

Além de `χ_hg(P_1) = 1` e `χ_hg(P_2) = 2`. Todos os valores caem dentro das
cotas conhecidas `4⌊n/12⌋+1 ≤ χ_hg ≤ 2(n+3)/3`.

### O que os dados mostram

**O adversário muda a ordem de grandeza do problema.** Calculando também o
número cromático harmônico *estático* `χ_h` das mesmas instâncias, obtém-se:

| | cresce como | n=16 | n=100 (extrapolado) |
|---|---|---|---|
| `χ_h` (sem jogo) | Θ(√n) | 7 | ~15 |
| `χ_hg` (com jogo) | Θ(n) | 9 | ~43 |

A razão `χ_hg/χ_h` é ilimitada. Isso não é conjectura: decorre do limite de
contagem que rege `χ_h` (cada aresta exige um par distinto, logo `k = Ω(√n)`)
combinado às cotas já demonstradas para `χ_hg`.

**Os ciclos seguem um padrão fechado.** `χ_hg(C_n) = ⌊2n/5⌋ + 3` vale em
quatorze pontos consecutivos (n = 4 a 17). A inclinação 2/5 daí decorrente
supera a inclinação 1/3 da cota inferior conhecida, indicando que essa cota não
é assintoticamente justa.

Para caminhos, `χ_hg(P_n) = ⌊(n+10)/3⌋` ajusta n = 9 a 16, com confiança menor:
uma conjectura anterior para ciclos, que ajustava seis pontos, foi refutada
pelo primeiro ponto novo calculado.

---

## Instalação

Requer Python 3.10+.

```bash
pip install -r requirements.txt
```

Duas dependências: `networkx` e `matplotlib`.

## Uso

Calcular `χ_hg` para caminhos e ciclos até 12 vértices:

```bash
python experimentos.py --topologia ambas --n 3 12
```

Gravar em CSV (escrito a cada instância, para sobreviver a interrupções):

```bash
python experimentos.py --topologia ciclo --n 3 16 --csv resultados.csv
```

Ver a busca valor a valor de `k`:

```bash
python experimentos.py --topologia ciclo --n 10 --detalhado
```

Verificar a corretude:

```bash
python testes.py
```

Jogar contra a IA, em tabuleiro clicável:

```bash
python jogar.py --topologia ciclo --n 10 --k 5 --jogador Bob --grafico
```

Clique num vértice e depois numa cor; a paleta destaca em verde as cores
legais. Com `--jogador nenhum` a IA joga contra si mesma, avançando no espaço.

### Opções principais

| Opção | Efeito |
|---|---|
| `--topologia` | `caminho`, `ciclo` ou `ambas` |
| `--n N_MIN N_MAX` | intervalo de vértices; um valor só = instância única |
| `--k K` | testa apenas esse `k`, em vez de procurar o `χ_hg` |
| `--csv ARQUIVO` | grava a tabela de resultados |
| `--simetria` | `auto`, `sim`, `nao` — veja *Canonização*, abaixo |
| `--margem-memo M` | reduz o consumo de memória ao custo de tempo |

O motor aceita **qualquer grafo** do NetworkX, não apenas caminhos e ciclos:

```python
import networkx as nx, jch
print(jch.alice_vence(nx.star_graph(5), k=6))
```

---

## Estrutura

| Arquivo | Papel |
|---|---|
| `jch.py` | Motor: topologias, estado do jogo, validador harmônico, Minimax com poda Alfa-Beta, cálculo de `χ_hg` |
| `experimentos.py` | Baterias de teste variando `n`, com métricas e saída em CSV |
| `testes.py` | Suíte de corretude |
| `jogar.py` | Partida interativa humano × IA |
| `tabuleiro.py` | Tabuleiro clicável (usado por `jogar.py --grafico`) |
| `conferir_paralelismo.py` | Mede o efeito da execução em múltiplos processos |
| `legado_guloso/` | Código de um projeto anterior — **outro jogo**, veja abaixo |

[`DOCUMENTACAO.md`](DOCUMENTACAO.md) traz a referência completa: como o motor
funciona por dentro, todas as opções, e a avaliação individual de cada técnica.

---

## Como funciona

A busca é **exaustiva**: não há corte de profundidade nem função de avaliação
heurística, de modo que os valores são exatos. Quatro reduções, todas
preservando o valor do jogo, tornam isso viável:

**Término antecipado.** As restrições do jogo são monótonas — colorir um
vértice apenas remove opções dos demais. Assim que um vértice fica sem cor
legal, nunca mais será colorível e a partida já está decidida para Bob. Não é
preciso jogar até o fim.

**Simetria de cores.** Duas cores ainda não usadas em lugar nenhum são
indistinguíveis. Basta considerar as cores já usadas mais *uma* cor nova, o que
reduz o fator de ramificação inicial de `k` para 1.

**Tabela de transposição.** Ordens distintas de jogadas convergem para o mesmo
estado. Em `P_16`, 57% dos nós são resolvidos por consulta à memória.

**Poda da primeira jogada.** Com o tabuleiro vazio, jogar em `v` ou na imagem
de `v` por um automorfismo leva a posições isomorfas — basta um representante
por órbita. Em `P_n`, metade dos vértices; em `C_n`, um só.

### Canonização por automorfismo: uma troca, não um ganho

Canonizar *todo* estado pelos automorfismos do grafo colapsa mais estados, mas
exige testar `|Aut(G)|` permutações por nó. Medido em `C_15`:

| | tempo | memória |
|---|---|---|
| com canonização | 416 s | 85 MB |
| sem | **164 s** | 375 MB |

O padrão `auto` escolhe a opção que gasta menos memória — estourar RAM mata o
processo, enquanto lento só demora. Com RAM sobrando e tempo apertado, use
`--simetria nao`.

### Sobre a poda Alfa-Beta

Como o valor do jogo é booleano e a janela inicial `(False, True)` é total, a
janela nunca se estreita antes do corte: os valores devolvidos são sempre
exatos e podem ser memoizados com segurança. Isso deixaria de valer ao
introduzir limite de profundidade com heurística de valores reais — aí a
memória precisaria guardar limitantes e a profundidade na chave.

---

## Corretude

`testes.py` cruza o motor otimizado com uma segunda implementação, escrita
direto do enunciado das regras, sem memoização, simetria ou poda. As duas
concordam em todas as instâncias ao alcance da segunda (`P_1`–`P_7`,
`C_3`–`C_7`).

Complementarmente: ligar ou desligar cada técnica de redução, em todas as
combinações, não altera nenhum resultado; uma partida com jogo ótimo e
`k = χ_hg` termina em coloração que um validador independente aprova; e o
validador acerta os casos construídos manualmente no documento do TCC.

---

## Limitações

O recurso limitante é **memória**, não tempo. O consumo é de cerca de 22 bytes
por nó expandido, o que projeta ~48 GB para `P_17` e ~340 GB para `P_18`.

Três técnicas usuais de busca adversarial foram implementadas, medidas e
**descartadas** por degradarem o desempenho: ordenação heurística de jogadas,
heurística *killer move* e paralelização por decomposição de subárvores. Em
todos os casos a causa é a mesma — a tabela de transposição já captura as
transposições de forma eficiente, e qualquer técnica que altere a ordem de
visitação ou fragmente a memória reduz a taxa de acertos mais do que compensa.
Os números estão em `DOCUMENTACAO.md`.

---

## A pasta `legado_guloso/`

Contém três arquivos de um projeto anterior, que implementam **outro jogo**: a
coloração gulosa sobre o grafo da redução a partir de fórmulas POS-CNF, usada
nas provas de PSPACE-completude. Não fazem parte dos resultados deste trabalho
e estão preservados apenas como referência.

Estavam inexecutáveis — entre outros defeitos, a recursão do Minimax nunca
disparava, porque o valor de retorno (uma tupla) era comparado com `True`.
Foram corrigidos; cada correção está marcada com `[corrigido]` no código.

---

## Referência

O jogo e as cotas teóricas vêm de:

> SALES, C. L.; MARTINS, N.; NISSE, N.; SAMPAIO, R. **The Harmonious Coloring
> Game**. HAL preprint hal-04710512, 2024.

Os capítulos do TCC que descrevem esta implementação encontram-se em
`monografia/`.
