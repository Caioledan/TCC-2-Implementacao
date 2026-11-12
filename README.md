# Jogo de Coloração Harmônica em Caminhos e Ciclos

Código do TCC de Caio Lemos Dantas (UFC Russas). O objetivo, conforme o
documento de qualificação, é determinar **empiricamente os valores exatos de
χ_hg(P_n) e χ_hg(C_n)** — o menor número de cores k para o qual Alice tem
estratégia vencedora no Jogo de Coloração Harmônica — usando busca adversarial
Minimax com poda Alfa-Beta.

## Instalação

```bash
pip install -r requirements.txt
```

## Uso rápido

Calcular χ_hg para caminhos e ciclos de 3 a 12 vértices:

```bash
python experimentos.py --topologia ambas --n 3 12
```

Gravar a bateria em CSV, parando quando uma instância passar de 5 minutos:

```bash
python experimentos.py --topologia ciclo --n 3 15 --csv resultados.csv --tempo-limite 300
```

Ver a busca k a k em uma instância só:

```bash
python experimentos.py --topologia ciclo --n 10 --detalhado
```

Jogar contra a IA (você de Bob, Alice jogando ótimo, em C_10 com 5 cores — o
exemplo da Figura 2 do documento):

```bash
python jogar.py --topologia ciclo --n 10 --k 5 --jogador Bob
```

Rodar a suíte de corretude:

```bash
python testes.py
```

## Estrutura

| Arquivo | Papel |
| --- | --- |
| `jch.py` | Núcleo: topologias P_n/C_n, estado do jogo, validador harmônico, Minimax com poda Alfa-Beta, cálculo de χ_hg, visualização |
| `experimentos.py` | Baterias de teste variando n, com métricas e saída em CSV (Seção 5.4) |
| `jogar.py` | Partida interativa humano × IA |
| `testes.py` | Corretude: motor otimizado cruzado com uma implementação de referência por força bruta |
| `legado_guloso/` | Os três arquivos originais, corrigidos — **outro jogo**, veja abaixo |

## O que estava errado no código original

Os três arquivos que existiam (`jogo.py`, `minimax.py`, `reducao.py`) são
trechos colados de listagens LaTeX — ainda havia marcadores como
`|\label{lst:reducao:2}|` no meio do código. Eles implementam o **jogo de
coloração gulosa** sobre o grafo da redução a partir de fórmulas POS-CNF (a
construção das provas de PSPACE-completude), e **não** o Jogo de Coloração
Harmônica do TCC. Foram movidos para `legado_guloso/` e corrigidos; cada
correção está marcada com `[corrigido]` no código.

Os defeitos que impediam a execução:

1. **`minimax.py` — a recursão nunca disparava.** `minimax(...)` devolve uma
   tupla de 4 elementos, mas era comparada com `minimax(...) == True`. Em
   Python `tupla == True` é sempre `False`, então nenhum dos dois ramos
   recursivos executava e a função sempre caía no valor de fallback. Esse era
   o bug central: o algoritmo não fazia busca nenhuma.
2. **`reducao.py` — função inexistente.** `reducao()` chamava
   `criar_vertices_variavel(formula, G)`, que nunca era definida: o corpo
   dela estava solto no nível do módulo, sem `def`, e rodava na importação com
   `formula` e `G` indefinidos (`NameError`).
3. **`reducao.py` — nome trocado.** Chamava `criar_ciclo_clausula` (singular);
   a função se chama `criar_ciclos_clausula`.
4. **Imports ausentes em toda parte.** `nx`, `colors`, `jogadas`, `minimax`,
   `colorir_vertice`, `grafo_colorido`, `vertice_nao_colorivel` e
   `pegar_vertices_nao_coloridos` eram usados sem importação.
5. **`mostrar_grafo` não existia** em lugar nenhum, embora `jogo.py` a
   chamasse a cada turno.
6. **Paleta de 4 cores.** `pegar_menor_cor` incrementava sem limite e estourava
   `KeyError` em `colors[5]`.
7. **`grafo_colorido`** testava `colors[qtd_cores + 1]`, o que também dava
   `KeyError` e só detectava estouro de exatamente uma cor acima do orçamento.
8. **`vertice_nao_colorivel`** testava vértices já coloridos e usava
   `len(cores) >= k`, que dá falso positivo quando algum vizinho tem cor acima
   de k.
9. **`jogadas[input(...)]`** quebrava com `KeyError` a qualquer erro de
   digitação.
10. **Explosão combinatória.** Sem memoização a árvore tem ordem n!; nem a
    instância de 9 vértices terminava. A instância original de 27 vértices
    continua fora de alcance e está marcada como tal.

## O jogo implementado (`jch.py`)

Regras, conforme o Capítulo 1 do documento. Ao colorir v com a cor c:

- **(a)** nenhum vértice a distância ≤ 2 de v pode já ter a cor c;
- **(b)** nenhuma aresta já colorida pode ter o mesmo par de cores que alguma
  das novas arestas incidentes a v.

Alice vence se todos os vértices forem coloridos; caso contrário Bob vence.

Três decisões de modelagem que valem menção na monografia:

- **Término antecipado.** As restrições são monótonas: colorir um vértice só
  remove opções dos demais. Assim que um vértice não colorido fica sem
  nenhuma cor legal, ele nunca mais será colorível e a partida já está
  decidida para Bob — não é preciso jogar até o fim.
- **Simetria de cores.** Duas cores ainda não usadas em lugar nenhum são
  indistinguíveis. Basta considerar as cores já usadas mais *uma* cor nova, o
  que corta o fator de ramificação de k para (cores usadas + 1). Na interface
  com uma pessoa (`jogar.py`) essa restrição é desligada, porque quem joga
  quer poder escolher qualquer cor.
- **Simetria do grafo.** Estados relacionados por um automorfismo (reflexão em
  P_n, grupo diedral em C_n) têm o mesmo valor. Canonizar o estado antes de
  consultar a memória corta ~10× os nós em ciclos. Em caminhos o grupo tem só
  2 elementos e o custo da canonização não se paga — por isso o padrão `auto`
  liga em ciclos e desliga em caminhos.

Sobre a poda Alfa-Beta: como o valor do jogo é booleano e a janela inicial
(False, True) é total, a janela nunca se estreita antes do corte. Os valores
devolvidos são sempre exatos, o que torna seguro memoizá-los. **Isso muda** ao
introduzir limite de profundidade com heurística de valores reais — aí a
memória precisará guardar limitantes (EXATO / LIMITE_INF / LIMITE_SUP) e a
profundidade como parte da chave. O comentário está no código.

## Corretude

`testes.py` cruza o motor otimizado com uma segunda implementação, escrita
direto do enunciado das regras e sem nenhuma otimização. Os dois concordam em
todas as instâncias testadas (P_1 a P_7, C_3 a C_7). Além disso:

- ligar/desligar memoização, simetria e ordenação não muda nenhum resultado;
- uma partida com jogo ótimo dos dois lados e k = χ_hg termina numa coloração
  que um validador independente confirma ser harmônica;
- a hipótese de monotonicidade em k (Alice vencer com k implicar vencer com
  k+1) é verificada empiricamente — ela **não** está provada para o JCH, e a
  busca por "o menor k" depende dela.

## Resultados obtidos

Reproduza com `python experimentos.py --topologia ambas --n 1 14 --csv resultados.csv`.
Busca exaustiva, sem corte de profundidade — os valores abaixo são **exatos**
(condicionados à monotonicidade em k, discutida acima).

| n | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **χ_hg(P_n)** | 1 | 2 | 3 | 3 | 4 | 4 | 5 | 5 | 6 | 6 | 7 | 7 | 7 | 8 |
| **χ_hg(C_n)** | — | — | 3 | 4 | 5 | 5 | 5 | 6 | 6 | 7 | 7 | 7 | 8 | 8 |

Tempo na máquina de desenvolvimento: P_14 em 146 s (29,3 M nós), C_14 em 91 s
(2,1 M nós). `resultados.csv` traz nós expandidos, podas, acertos de memória e
tempo por instância.

Duas conferências contra o documento de qualificação:

- **χ_hg(C_6) = 5**, coincidindo com o χ_h(C_6) = 5 discutido na Figura 1.
- **χ_hg(C_10) = 7 > 5**, ou seja, com k = 5 Bob de fato vence em C_10 — é
  exatamente o desfecho da Figura 2. Como o documento observa que C_10 admite
  coloração harmônica estática com 5 cores, isso confirma empiricamente
  χ_h(C_10) < χ_hg(C_10).

Uma observação para investigar no TCC II: em caminhos os valores seguem
⌈n/2⌉ + 1 de n = 2 até n = 12, mas **quebram em n = 13** (7, e não 8). Vale
confirmar se o padrão se restabelece em n = 15, 16.

## O que falta para o TCC II

Cobrindo o cronograma da Tabela 2:

- **Item 7 — função heurística.** O gancho existe (`Contexto.ordenar` e
  `EstadoJCH.liberdade`, que mede o "grau de perigo" de esgotamento descrito
  na Seção 5.2), mas hoje a ordenação custa mais do que economiza e vem
  desligada por padrão. Falta o limite de profundidade com avaliação
  heurística nas folhas — e vale registrar na monografia que uma busca
  truncada devolve *estimativas*, não os valores exatos que são o objetivo do
  trabalho; ela serve para conjecturar, não para concluir.
- **Item 8 — escala.** A busca exaustiva chega a n ≈ 13–14 em minutos. Para ir
  além, os caminhos naturais são estreitar a janela de busca de k (começar do
  limite inferior teórico em vez de k = 1), decompor o caminho em blocos
  independentes, ou reescrever o núcleo com bitboards.
- **Item 9 — análise.** O CSV já traz as colunas `lim_inf` e `lim_sup` das
  Equações 4.1/4.2 para a comparação com os limites de Sales et al. (2024).
