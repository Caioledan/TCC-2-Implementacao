# Documentação do projeto — Jogo de Coloração Harmônica

Referência completa do código do TCC *Jogo de Coloração Harmônica em Caminhos
e Ciclos* (Caio Lemos Dantas, UFC Campus Russas).

Este arquivo é o detalhado; o `README.md` é a versão curta. Escrito para dois
usos: entender o projeto por dentro, e conseguir explicá-lo a terceiros.

---

## Índice

1. [Em uma página](#1-em-uma-página)
2. [Os resultados](#2-os-resultados)
3. [As conjecturas](#3-as-conjecturas)
4. [As regras do jogo](#4-as-regras-do-jogo)
5. [Mapa dos arquivos](#5-mapa-dos-arquivos)
6. [Como o motor funciona](#6-como-o-motor-funciona)
7. [As otimizações, uma a uma](#7-as-otimizações-uma-a-uma)
8. [O que foi tentado e NÃO funcionou](#8-o-que-foi-tentado-e-não-funcionou)
9. [Perguntas do orientador, respondidas](#9-perguntas-do-orientador-respondidas)
10. [Referência de `jch.py`](#10-referência-de-jchpy)
11. [Os programas e suas opções](#11-os-programas-e-suas-opções)
12. [Corretude: por que confiar nos números](#12-corretude-por-que-confiar-nos-números)
13. [Custo: tempo e memória](#13-custo-tempo-e-memória)
14. [Rodar num cluster](#14-rodar-num-cluster)
15. [O código legado](#15-o-código-legado)
16. [O que fazer em seguida](#16-o-que-fazer-em-seguida)
17. [Mapa para o TCC](#17-mapa-para-o-tcc)

---

## 1. Em uma página

Dado um caminho `P_n` ou um ciclo `C_n`, o programa determina o **número
cromático harmônico do jogo** `χ_hg` — o menor número de cores `k` para o qual
Alice tem estratégia vencedora no Jogo de Coloração Harmônica.

Faz isso por **busca exaustiva**: constrói a árvore completa do jogo com
Minimax e poda Alfa-Beta e decide com certeza quem vence. Não há heurística,
não há corte de profundidade, não há estimativa. Os valores são exatos.

O preço é alcance. Hoje: caminhos até n=16, ciclos até n=17. O gargalo é
**memória**, não tempo.

Resumo em uma frase para o orientador: *é um resolvedor exato de jogos
combinatórios, cuja viabilidade vem de três reduções — simetria de cores,
tabela de transposição e simetria do grafo — e cujo limite prático é a RAM
consumida por essa tabela.*

---

## 2. Os resultados

| n | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **χ_hg(P_n)** | 1 | 2 | 3 | 3 | 4 | 4 | 5 | 5 | 6 | 6 | 7 | 7 | 7 | 8 | 8 | 8 | ? |
| **χ_hg(C_n)** | — | — | 3 | 4 | 5 | 5 | 5 | 6 | 6 | 7 | 7 | 7 | 8 | 8 | 9 | 9 | 9 |
| limite inferior | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 5 | 5 | 5 | 5 | 5 | 5 |
| limite superior | 3 | 4 | 4 | 5 | 6 | 6 | 7 | 8 | 8 | 9 | 10 | 10 | 11 | 12 | 12 | 13 | 14 |

Os limites são as Equações 4.1/4.2 do TCC I (Sales *et al.*, 2024):
`4⌊n/12⌋+1 ≤ χ_hg ≤ 2(n+3)/3`. Todo valor obtido cai dentro deles, o que é a
primeira conferência de sanidade.

Três conferências contra o documento de qualificação:

- **χ_hg(C₆) = 5** coincide com `χ_h(C₆) = 5` da Figura 1.
- **χ_hg(C₁₀) = 7 > 5**: com 5 cores Bob vence em C₁₀ — é o desfecho da
  Figura 2. Como C₁₀ admite coloração harmônica estática com 5 cores, isso
  confirma computacionalmente que `χ_h(G) < χ_hg(G)` pode ocorrer.
- **χ_hg(P₄) = 3**, o exemplo da introdução, reobtido automaticamente.

Observação digna de nota: **a partir de n=15 os ciclos ultrapassam os
caminhos** — a primeira vez que isso ocorre na série.

---

## 3. As conjecturas

### Ciclos — forte

**χ_hg(C_n) = ⌊2n/5⌋ + 3**, válida em **14 pontos consecutivos** (n = 4 a 17),
falhando apenas em n=3.

A estrutura por trás é uma alternância de grupos de tamanho 3 e 2:

```
[5-7]→5   [8-9]→6   [10-12]→7   [13-14]→8   [15-17]→9
   3         2          3            2           3
```

Isso dá inclinação **2/5 = 0,4**.

Próximo teste: **C₁₈ = 10**, que abriria um grupo de 2. Se der 9, a alternância
cai.

### Caminhos — fraca

**χ_hg(P_n) = ⌊(n+10)/3⌋** bate em n = 9 a 16 (8 pontos), mas merece
desconfiança. Os grupos dos caminhos são:

```
[3-4]→3  [5-6]→4  [7-8]→5  [9-10]→6  [11-13]→7  [14-16]→8
   2        2        2         2          3          3
```

Ler os dois últimos grupos de 3 como "agora é de 3 em 3" é exatamente o erro
que foi cometido com os ciclos: lá a sequência `7,7,7,8,8` parecia de 3 em 3 e
na verdade alternava. Se os caminhos também alternarem, o grupo [14-…] pode ter
tamanho 4 e `P₁₇ = 8`.

Próximo teste: **P₁₇**. A conjectura prevê 9.

### Sobre os limites teóricos

O limite inferior de Sales *et al.* cresce a **1/3** por vértice. Os ciclos
crescem a **2/5**. Portanto o limite inferior **não** é assintoticamente justo,
e a folga entre ele e o valor verdadeiro **aumenta** com n. Esse é um resultado
mais interessante do que a coincidência de inclinações que se suspeitou antes
de medir C₁₅.

---

## 4. As regras do jogo

Dados um grafo `G` e um inteiro `k > 0`, Alice e Bob alternam turnos,
**começando por Alice**. Em cada turno o jogador escolhe um vértice ainda não
colorido e lhe atribui uma cor de `{1, …, k}`, de modo que a coloração parcial
continue harmônica:

- **(a)** nenhum vértice a distância no máximo 2 do escolhido já tem essa cor;
- **(b)** nenhuma aresta já colorida usa o mesmo par de cores que alguma das
  novas arestas criadas pela jogada.

**Alice vence** se todos os vértices forem coloridos; **Bob vence** caso
contrário.

A regra (b) não é consequência da (a). Em `P₆` com a coloração `1,2,3,4,1,2`
nada se repete a distância ≤ 2, mas as arestas `v1v2` e `v5v6` formam ambas o
par `{1,2}`. Esse caso está em `testes.py`.

---

## 5. Mapa dos arquivos

| Arquivo | Linhas | Papel |
| --- | --- | --- |
| `jch.py` | 839 | **O motor.** Grafos, estado, regras, Minimax, χ_hg, desenho. |
| `experimentos.py` | 171 | Baterias variando n; tabela e CSV. **É o que gera os dados do TCC.** |
| `testes.py` | 216 | Corretude: motor otimizado × força bruta independente. |
| `jogar.py` | 157 | Partida humano × IA no terminal. |
| `tabuleiro.py` | 338 | Tabuleiro clicável (usado por `jogar.py --grafico`). |
| `conferir_paralelismo.py` | 129 | Prova que o modo paralelo é mesmo paralelo, e o mede. |
| `gerar_pdf.py` | 441 | Converte esta documentação em PDF. |
| `legado_guloso/` | 388 | Os três arquivos originais, corrigidos. **Outro jogo.** |

Dependências: todos importam `jch.py`; `jch.py` não importa nenhum dos outros.
`jogar.py` só carrega `tabuleiro.py` quando `--grafico` é usado.

---

## 6. Como o motor funciona

### 6.1 O estado é um vetor

A classe `EstadoJCH` guarda a partida. O essencial:

```python
self.cores     # lista de n inteiros: 0 = sem cor, 1..k = cor
self.pares     # conjunto de pares (a,b) já usados por arestas coloridas
self.contagem  # contagem[c] = quantos vértices usam a cor c
```

O grafo nunca muda durante a partida — só o vetor `cores`. Dois campos são
pré-calculados uma vez: `self.adj` (vizinhos) e `self.n2` (vértices a distância
1 ou 2, que é a regra (a)).

`self.pares` poderia ser recalculado sempre, mas manter incrementalmente é
muito mais rápido.

### 6.2 Jogadas são aplicadas e desfeitas no lugar

A busca visita centenas de milhões de estados. Copiar o grafo a cada nó seria
inviável, então usa-se *make/unmake move*:

```python
registro = est.aplicar(v, c)   # colore v, devolve o necessário para reverter
...                            # desce na árvore
est.desfazer(v, registro)      # volta ao estado anterior
```

O `registro` são os pares de cores que a jogada acrescentou. Como a jogada só é
aplicada se for legal, esses pares não existiam antes — removê-los restaura
exatamente o estado anterior.

### 6.3 Legalidade

`cores_legais(v)` faz as duas checagens:

```python
proibidas = 0
for u in self.n2[v]:
    proibidas |= 1 << cores[u]      # regra (a), como máscara de bits
...
if proibidas >> c & 1:
    continue
for cu in vizinhos:                 # regra (b)
    if par(c, cu) in pares:
        break
```

A máscara de bits é só velocidade — a função é chamada centenas de milhões de
vezes.

### 6.4 Fim de jogo, e a monotonicidade

Dois casos, detectados em `jogadas_ou_bloqueio()`:

1. **Todos coloridos** → Alice vence.
2. **Algum vértice sem cor ficou sem nenhuma cor legal** → Bob vence.

O caso 2 é uma poda forte e exige um argumento. As restrições do JCH são
**monótonas**: colorir um vértice só *remove* opções dos outros, nunca devolve.
Logo, assim que um vértice trava, nunca mais destrava, e a partida já está
decidida — não é preciso jogar até não haver mais jogada nenhuma.

As duas coisas são feitas na mesma varredura, porque ambas exigem calcular as
cores legais de todos os vértices sem cor.

### 6.5 Minimax com poda Alfa-Beta

`_alfa_beta()` devolve `True` se Alice vence a partir daquele estado com jogo
ótimo dos dois lados.

- **Alice é MAX**: quer `True`. Basta uma jogada que leve à vitória.
- **Bob é MIN**: quer `False`. Precisa que *todas* levem à derrota de Alice.

Como o valor é **booleano**, a poda Alfa-Beta se reduz a algo intuitivo: *pare
assim que achar um filho que te serve*.

Há uma consequência técnica que vale registrar na monografia. A janela inicial
é `(False, True)` — a janela total. Como o domínio tem dois valores, ela nunca
se estreita antes do corte, logo todo valor devolvido é exato e é seguro
memoizá-lo.

> **Atenção para quem for mexer:** isso deixa de valer com limite de
> profundidade + heurística de valores reais. Aí a janela estreita, os valores
> viram limitantes, e a memória precisa de marcadores (EXATO / LIMITE_INF /
> LIMITE_SUP) e da profundidade na chave.

### 6.6 Como se obtém χ_hg

`numero_cromatico_harmonico_de_jogo()` testa `k = 1, 2, 3, …` em ordem
crescente e para no primeiro em que Alice vence.

Como `χ_hg(G) = min{k : Alice tem estratégia vencedora}` e a varredura é
crescente testando todo k, o primeiro acerto **é** esse mínimo. **Não depende
de o jogo ser monótono em k** — dependeria se a busca fosse binária.

Medido em P₁₃: os k baixos são irrelevantes no custo. `k=1` a `5` somam 1,1 s
dos 26,8 s totais; `k=6` custa 8,7 s e `k=7` custa 17,0 s. **Os dois últimos k
são 95% do trabalho.** Por isso não adianta tentar pular o início da varredura.

---

## 7. As otimizações, uma a uma

Todas são **exatas**: não aproximam nada, só evitam trabalho repetido ou
equivalente. Sem elas a busca não sai de instâncias triviais.

### 7.1 Simetria de cores — `candidatas()`

Duas cores que ainda **não apareceram em lugar nenhum** são indistinguíveis:
trocar os rótulos de uma pela outra leva o estado nele mesmo. Logo basta
considerar **as cores já usadas mais uma cor nova**.

```python
for c in range(1, self.k + 1):
    if contagem[c]:          # cor já usada
        candidatas.append(c)
    elif not nova:           # a primeira cor ainda não usada
        candidatas.append(c)
        nova = True
```

Em P₁₆ com k=8, no tabuleiro vazio isso devolve `[1]`; depois de uma jogada,
`[1, 2]`; com três cores em uso, `[1,2,3,4]` em vez de 8 opções.

O mesmo argumento garante que a detecção de bloqueio continua correta: se a
primeira cor nova é ilegal para `v`, qualquer outra cor não usada também é.

### 7.2 Tabela de transposição — a peça central

Ordens de jogada diferentes chegam ao mesmo estado. A tabela guarda o valor já
calculado, indexado pelo estado canônico mais o jogador da vez.

A consulta vem **antes** da detecção de bloqueio e da geração de jogadas, de
propósito: as duas exigem calcular as cores legais de todos os vértices sem
cor, trabalho que um acerto de memória dispensa.

Em P₁₆, 511 milhões dos 910 milhões de nós são resolvidos pela memória.

**É a peça que torna tudo viável, e é também a que consome a RAM.** Quase todas
as decisões de projeto giram em torno dela.

### 7.3 Chave em `bytes` — o que destravou o P₁₇

A chave era uma tupla de inteiros do Python: ~216 bytes por entrada. Virou um
objeto `bytes` (um byte por vértice mais um do jogador): ~47 bytes.

Efeito medido em P₁₄: **1,8 GB → 410 MB**, com o tempo caindo de 206 s para
123 s. Foi essa mudança, e não as outras, que tirou o projeto do limite em que
ele morria por falta de memória.

### 7.4 Poda da primeira jogada — `representantes_de_vertice()`

Com o tabuleiro vazio, jogar em `v` ou na imagem de `v` por um automorfismo
leva a posições isomorfas. Basta analisar um representante de cada órbita:

- em `P_n` a reflexão emparelha `v_i` com `v_{n+1-i}` → basta ir do primeiro
  vértice ao do meio (em P₁₆: v1 a v8);
- em `C_n` o grupo diedral é transitivo → basta **v1**.

Custa uma conta antes da busca começar. Efeito em P₁₄: 206 s → 138 s, e 7,9 M →
5,5 M estados.

### 7.5 Normalização de cores

A chave sempre passa por uma renomeação das cores na ordem em que aparecem
varrendo `v1 … vn`. Isso **não** é automático: as cores são introduzidas em
ordem crescente *no tempo*, não de índice de vértice. Colorir `v6` de 1 e
depois `v1` de 2 produz `(2,…,1,…)`, que só vira `(1,…,2,…)` depois da
normalização. Sem ela, P₁₂ expande 574.613 nós em vez de 445.239.

### 7.6 Canonização por automorfismo — **uma troca, não um ganho**

Estados relacionados por um automorfismo do grafo valem o mesmo, então o estado
pode ser levado ao seu representante canônico antes de consultar a memória.
Mas isso exige testar `|Aut(G)|` permutações **por nó**.

Medido em C₁₅:

| | tempo | nós | memória |
|---|---|---|---|
| com canonização | 416 s | 7,4 M | 85 MB |
| sem canonização | **164 s** | 29,2 M | 375 MB |

**2,5× mais rápido sem ela, a 4,4× mais memória.** Não é otimização, é troca.

O padrão `auto` liga em ciclos e desliga em caminhos — ou seja, escolhe a opção
que gasta **menos memória**, pelo critério de que estourar RAM mata o processo
enquanto lento só demora. Com RAM sobrando e tempo apertado (o caso típico num
cluster), use `--simetria nao`.

---

## 8. O que foi tentado e NÃO funcionou

Esta seção é conteúdo de monografia: são resultados negativos medidos, e
respondem de antemão perguntas que uma banca faria.

### 8.1 Heurística *killer move*

Ideia padrão de busca adversarial: guardar, por profundidade, as jogadas que
causaram corte e testá-las primeiro.

| P₁₃ | sem killer | com killer |
|---|---|---|
| k=6 | 5,4 s / 586 mil nós | 9,1 s / 847 mil nós |
| k=7 | 12,2 s / 1,52 M nós | 14,8 s / 1,58 M nós |

**Piorou.** A tabela de transposição já resolve as transposições, e reordenar
as jogadas desorganiza a ordem em que a memória é preenchida — perde-se mais em
acertos de memória do que se ganha em cortes. Fica disponível via
`usar_killers=True` para reproduzir.

### 8.2 Ordenação heurística de jogadas

`EstadoJCH.liberdade()` mede o "grau de perigo de esgotamento de cores" descrito
na Seção 5.2 do TCC I, e `_ordenar_jogadas` a usa para ordenar (Bob tenta
primeiro o que mais estrangula; Alice, o que mais preserva liberdade). Custa
mais do que economiza; desligada por padrão, disponível em `--ordenar`.

### 8.3 Paralelismo por subárvore da raiz

Cada primeira jogada de Alice num processo. Implementado e **verificado
correto** (concorda com o sequencial em 18 instâncias), mas:

| P₁₃ | sequencial | 4 processos | 7 processos |
|---|---|---|---|
| k=6 (Bob vence) | 5,7 s | 7,5 s (0,76×) | 9,2 s (0,62×) |
| k=7 (Alice vence) | 12,4 s | 38,7 s (0,32×) | 35,4 s (0,35×) |

**Mais lento em todos os casos**, e com 2,9× a 6,8× de trabalho duplicado.

O motivo é que cada processo precisa da **própria** tabela de transposição.
Subárvores de raízes diferentes convergem para montes de estados iguais; hoje
elas dividem esse trabalho, e separar em processos destrói o compartilhamento.
A memória total fica 3–7× maior — e memória é justamente o recurso escasso.

**Paralelismo aqui briga com a memoização, e a memoização ganha.**

Conclusão operacional: **não use `--processos` em produção.** Ele existe para
reproduzir a medição.

### 8.4 Pular os k baixos da varredura

Custam 4% do total (ver §6.6). Não há o que ganhar.

---

## 9. Perguntas do orientador, respondidas

### "Em que parte do código a primeira jogada é obrigada a ser cor 1? E a segunda, cor 2?"

**Não há caso especial para a primeira nem para a segunda jogada.** As duas
saem de uma regra geral única, em `EstadoJCH.candidatas()` (`jch.py`, §7.1
acima): considerar as cores já usadas mais uma cor nova.

- Tabuleiro vazio: `contagem` é toda zero, o laço pega `c=1` como a cor nova e
  para. Devolve `[1]`.
- Depois de Alice jogar a cor 1: `c=1` entra como usada e `c=2` como a nova.
  Devolve `[1, 2]`.

Conferível em uma linha:

```bash
python -c "import jch; e=jch.EstadoJCH(jch.caminho(16),8); print(e.candidatas()); e.aplicar(0,1); print(e.candidatas())"
```

A regra vale **em toda a profundidade da árvore**, não só nas duas primeiras
jogadas: com 3 cores em uso e k=8, testa 4 cores em vez de 8. As duas sugestões
são os casos de profundidade 1 e 2 de uma redução mais geral.

### "Dá para analisar só do primeiro vértice até o do meio do caminho?"

Sim, e está implementado — ver §7.4. É a única das três sugestões que ainda não
existia; as outras duas já estavam.

### "Dá para rodar em paralelo?"

Implementado, correto, e **mede pior** — ver §8.3. Para confirmar no hardware
de vocês:

```bash
python conferir_paralelismo.py --n 13 --processos 8
```

Ele roda nos dois modos, confere que o resultado bate, desenha a linha do tempo
dos processos (provando que são simultâneos) e imprime os três fatores: ganho
de tempo, multiplicador de memória e trabalho duplicado.

---

## 10. Referência de `jch.py`

### Construção de grafos

| Função | O que faz |
| --- | --- |
| `caminho(n)` | `P_n` com vértices `0..n-1` |
| `ciclo(n)` | `C_n` com vértices `0..n-1` (exige `n ≥ 3`) |
| `construir(topologia, n)` | despacha por nome: `"caminho"` ou `"ciclo"` |
| `rotulo(topologia, n)` | string de exibição: `"P_10"`, `"C_7"` |

> Os vértices são `0..n-1` internamente, mas aparecem como `v1..vn` em toda
> saída para o usuário, como no documento do TCC.

### Simetria

| Função | O que faz |
| --- | --- |
| `automorfismos_caminho(n)` | identidade e reflexão |
| `automorfismos_ciclo(n)` | grupo diedral, `2n` permutações |
| `escolher_automorfismos(topologia, n, usar_simetria="auto")` | aplica a política de §7.6 |
| `representantes_de_vertice(n, autos)` | um vértice por órbita (poda da raiz) |
| `normalizar_cores(cores)` | renomeia cores pela ordem de aparição |

### A classe `EstadoJCH`

| Método | O que faz |
| --- | --- |
| `completo()` | todos os vértices coloridos? |
| `candidatas(todas=False)` | cores que vale a pena considerar |
| `cores_legais(v, todas=False)` | cores legais para `v` |
| `jogadas_ou_bloqueio(todas=False)` | `(jogadas, -1)` ou `([], vértice_travado)` |
| `jogadas_legais(todas=False)` | lista de `(vértice, cor)` |
| `vertice_bloqueado()` | índice do vértice travado, ou `-1` |
| `liberdade()` | `(menor nº de cores disponíveis, total)` — gancho da heurística |
| `chave(jogador)` | representante canônico, em `bytes` |
| `aplicar(v, c)` / `desfazer(v, registro)` | transições in-place |
| `coloracao()` | dicionário `vértice → cor` |

O parâmetro **`todas`** merece nota. Por padrão (`False`) só as cores canônicas
são oferecidas — correto e rápido para a busca. Com `True`, todas as `k`. O
tabuleiro gráfico usa `True`, porque uma pessoa quer poder escolher a cor 4
mesmo que seja equivalente à cor 3 aos olhos do algoritmo. **A busca nunca usa
esse modo.**

### Busca

| Função | O que faz |
| --- | --- |
| `alice_vence(G, k, ...)` | `(venceu, métricas)` |
| `alice_vence_paralelo(G, k, processos=P, ...)` | idem, em processos (ver §8.3) |
| `melhor_jogada(est, jogador, ...)` | `(vértice, cor, alice_vence_depois)` |
| `numero_cromatico_harmonico_de_jogo(topologia, n, ...)` | `(χ_hg, histórico)` |
| `limites_teoricos(n)` | `(4⌊n/12⌋+1, ⌈2(n+3)/3⌉)` — Eq. 4.1/4.2 |

As métricas trazem `k`, `venceu`, `nos`, `podas`, `acertos_memo`,
`estados_memo` e `segundos`.

### Desenho e validação

| Função | O que faz |
| --- | --- |
| `cor_hex(c)` | cor de exibição; `0` vira cinza |
| `mostrar_grafo(G, cores, topologia, titulo, arquivo)` | figura estática; com `arquivo`, salva PNG |
| `coloracao_harmonica_valida(G, cores)` | **confere do zero** se a coloração é harmônica |

`coloracao_harmonica_valida` é deliberadamente independente do motor: recalcula
distâncias e pares a partir do grafo, sem usar nada que a busca mantém. Serve
para auditar o resultado da busca.

Para gerar figuras da monografia:

```python
import jch
jch.mostrar_grafo(jch.ciclo(6), [1,2,3,4,5,3], "ciclo",
                  titulo="Coloração harmônica de C_6 com 5 cores",
                  arquivo="figura_c6.png")
```

---

## 11. Os programas e suas opções

### `experimentos.py` — gera os dados do TCC

```bash
python experimentos.py --topologia ambas --n 1 14 --csv resultados.csv
```

| Parâmetro | Default | O que faz |
| --- | --- | --- |
| `--topologia` | `ambas` | `caminho`, `ciclo` ou `ambas` |
| `--n N_MIN N_MAX` | `3 10` | intervalo; um valor só = instância única |
| `--k K` | — | testa **só** esse `k` em vez de procurar o χ_hg |
| `--csv ARQUIVO` | — | grava a tabela (ver nota abaixo) |
| `--detalhado` | desligado | mostra o resultado de cada `k` |
| `--tempo-limite S` | — | interrompe se uma instância passar de `S` segundos |
| `--simetria` | `auto` | `auto`, `sim`, `nao` — ver §7.6 |
| `--margem-memo M` | `1` | só memoiza estados com ao menos `M` vértices sem cor; troca tempo por memória |
| `--sem-memo` | desligado | desliga a tabela de transposição (só para medir) |
| `--ordenar` | desligado | ordenação heurística (ver §8.2) |
| `--processos P` | — | paralelismo por subárvore — **não use em produção**, ver §8.3 |

Pedir `--n 1 14` com `--topologia ambas` roda `P_1…P_14` e `C_3…C_14`: ciclos
começam em 3 automaticamente, porque `C_1` e `C_2` não existem.

**O CSV é gravado após cada instância**, não só no fim. Numa varredura longa
isso é a diferença entre perder tudo e perder só a última instância quando o
processo morre.

#### Lendo a saída

```
instancia | n  | chi_hg | lim_inf | lim_sup | nos   | podas | acertos_memo | segundos
C_12      | 12 | 7      | 5       | 10      | 62800 | 14811 | 38482        | 2.2217
```

- **`chi_hg`** — o resultado; a única coluna que é resultado científico.
- **`lim_inf` / `lim_sup`** — limites de Sales *et al.*; o valor tem que cair
  entre eles.
- **`nos`** — estados visitados.
- **`podas`** — cortes da Alfa-Beta; cada um é uma subárvore evitada.
- **`acertos_memo`** — vezes que a memória devolveu resposta pronta.

> As três colunas de diagnóstico são a **soma de todos os k testados**, não só
> do vencedor. Use `--detalhado` para ver quebrado por `k`.

### `testes.py` — a validação

```bash
python testes.py
```

25 verificações, ~2 segundos. Detalhado em §12.

### `jogar.py` — jogar contra a IA

```bash
python jogar.py --topologia ciclo --n 10 --k 5 --jogador Bob --grafico
```

| Parâmetro | Default | O que faz |
| --- | --- | --- |
| `--topologia` | `ciclo` | `caminho` ou `ciclo` |
| `--n` | `10` | nº de vértices |
| `--k` | — | nº de cores; se omitir, calcula o χ_hg antes |
| `--jogador` | `Alice` | `Alice`, `Bob` ou `nenhum` (só assistir) |
| `--grafico` | desligado | tabuleiro clicável em vez do terminal |

No terminal, digita-se `vértice cor` (ex.: `9 3`). No modo gráfico, clica-se num
vértice e depois numa cor; a paleta destaca em verde as cores legais e apaga as
ilegais. Teclas `1`–`9` são atalho de cor, `Esc` desmarca, `q` sai. No modo
`nenhum`, espaço avança uma jogada da IA — bom para demonstrar.

O programa avisa na primeira linha quem vence com jogo ótimo. Com `k` menor que
χ_hg, jogue de **Bob** para ter chance; com `k ≥ χ_hg`, jogue de **Alice**.

**Para demonstrar:** `--topologia ciclo --n 10 --k 5 --jogador nenhum
--grafico` termina com `v9` travado — exatamente a Figura 2 do TCC I.

### `conferir_paralelismo.py`

```bash
python conferir_paralelismo.py --n 13 --processos 8
```

Roda a mesma instância nos dois modos, confere que concordam, desenha a linha
do tempo por PID (a sobreposição temporal é a prova de que são simultâneos) e
imprime ganho de tempo, multiplicador de memória e trabalho duplicado.

### `gerar_pdf.py`

```bash
python gerar_pdf.py                  # DOCUMENTACAO.md -> DOCUMENTACAO.pdf
python gerar_pdf.py README.md
```

Conversor de Markdown para PDF sem pandoc nem LaTeX — só `reportlab` e as
fontes DejaVu que vêm com o matplotlib (necessárias porque as fontes embutidas
do reportlab não têm `→`, `≤`, `⌈⌉`, que sairiam como quadrados pretos).

---

## 12. Corretude: por que confiar nos números

`testes.py` tem 25 verificações. O argumento central é a **dupla
implementação**: `_ref_alice_vence` é escrita direto do enunciado das regras,
relendo tudo do zero a cada chamada, sem memoização, sem simetria, sem poda. Se
alguma otimização tivesse alterado o valor do jogo, ela denunciaria.

| Teste | O que prova |
| --- | --- |
| `teste_validador` | O validador acerta os casos das Figuras 1 e 4, inclusive um que viola **só** a regra (b). |
| `teste_pequenos_casos` | χ_hg bate com os valores conferíveis à mão. |
| `teste_contra_referencia` | **O principal.** Motor × força bruta em `P_1…P_7` e `C_3…C_7`. |
| `teste_otimizacoes_nao_mudam_resultado` | As 8 combinações de memo/simetria/ordenação dão o mesmo χ_hg. |
| `teste_partida_otima_produz_coloracao_valida` | Partida ótima com `k = χ_hg` termina em coloração que o validador independente aprova. |
| `teste_monotonicidade` | Alice vencer com `k` implica vencer com `k+1`, `k+2`, `k+3`. |

O modo paralelo também foi verificado contra o sequencial em 18 instâncias
(P₂–P₁₁, C₃–C₁₀).

**Sobre o `teste_monotonicidade`:** essa propriedade **não** está provada para o
JCH, e o cálculo de χ_hg **não depende dela** (ver §6.6). Está ali como
observação empírica, não como hipótese de trabalho.

Para endurecer:

```python
teste_contra_referencia(n_max_caminho=8, n_max_ciclo=8)   # bem mais lento
teste_monotonicidade(n=9, folga=4)
```

---

## 13. Custo: tempo e memória

Medidos (tempo num notebook; a memória é independente de máquina):

| | nós | memória | tempo |
|---|---|---|---|
| P₁₄ | 19,7 M | 410 MB | 123 s |
| P₁₅ | 142,1 M | 2 988 MB | 1 082 s |
| P₁₆ | 272,5 M | 5 823 MB | 2 615 s |
| C₁₅ | 7,4 M | 85 MB | 849 s |
| C₁₆ | 37,5 M | 678 MB | 3 691 s |
| C₁₇ | 309,6 M | 5 307 MB | 6,7 h |

O consumo por nó é notavelmente estável em caminhos: 21,8 / 22,0 / 22,4 bytes.
A projeção de memória é confiável; a de tempo, menos.

### Projeção

| n | χ_hg prev. | caminhos | ciclos (c/ simetria) | ciclos (s/ simetria) |
|---|---|---|---|---|
| 17 | 9 | 48 GB / 6 h | — | — |
| 18 | 9 / 10 | 339 GB / 43 h | 41 GB / 40 h | 182 GB / 16 h |
| 19 | 9 / 10 | 678 GB / 4 dias | 332 GB / 10 dias | 1,4 TB / 4 dias |
| 20 | 10 / 11 | 6 TB / 32 dias | 2,6 TB / 60 dias | 11 TB / 24 dias |

**A parede é memória, não tempo.** Dias de execução dão conta do P₂₀ em
relógio; o que impede é precisar de 6 TB de RAM.

### Por que ciclos consomem menos que caminhos

C₁₆ usa 678 MB contra 5 823 MB do P₁₆ — é a canonização diedral colapsando
estados. Em compensação, C₁₇ leva 9× mais tempo que P₁₆ para uma contagem de
nós parecida, porque testa 2n permutações por nó. Ver §7.6.

### Medir antes de se comprometer

```python
import jch
k, h = jch.numero_cromatico_harmonico_de_jogo("ciclo", 14)
print(max(x["estados_memo"] for x in h), "estados")   # × ~80 bytes
```

---

## 14. Rodar num cluster

### Uma invocação por n

A memória volta ao sistema entre as execuções, e um estouro numa instância não
atrapalha as outras:

```bash
python experimentos.py --topologia caminho --n 17 --csv p17.csv
```

```bash
python experimentos.py --topologia ciclo --n 18 --simetria nao --csv c18.csv
```

### Escolha pela restrição que aperta

- RAM curta → mantenha a canonização (padrão).
- Tempo de fila curto e RAM sobrando → `--simetria nao`. Em C₁₈ isso é a
  diferença entre 16 h e 40 h; numa fila de 24 h, entre terminar e ser morto.
- Se mesmo assim faltar RAM → `--margem-memo 3` ou `4` troca tempo por memória.

### Não use `--processos`

Ver §8.3. Multiplica a memória pelo número de processos e, medido, é mais
lento.

### O que ainda falta

**Checkpoint e retomada.** Filas de cluster têm limite de walltime (24 h, 48 h).
Um P₁₉ de 4 dias **será morto** antes de terminar, e hoje perde-se o trabalho
da instância em curso. É o bloqueio prático mais sério para runs longos, e não
tem nada a ver com algoritmo.

**Paralelismo não resolve** — ver §8.3. A única arquitetura que atacaria o
problema certo é o build *free-threaded* do Python 3.14 (PEP 703), em que
threads compartilham a tabela de transposição. É reescrita com risco real e
ganho incerto.

**PyPy é o melhor custo-benefício não explorado.** O núcleo é Python puro
(`networkx` só na construção; `matplotlib` importado dentro da função de
desenho), então roda sem mudanças. Para laços de inteiros e dicionários,
5–15× é típico, e os dicionários do PyPy são mais compactos. Uma tarde para
testar.

---

## 15. O código legado

Os três arquivos originais do projeto (`jogo.py`, `minimax.py`, `reducao.py`),
corrigidos e funcionais, em `legado_guloso/`.

**Eles implementam outro jogo**: a coloração gulosa sobre o grafo da redução
POS-CNF, onde o jogador só escolhe o vértice (a cor é imposta pelo guloso) e a
única restrição é coloração própria. É a construção das provas de
PSPACE-completude, não o JCH.

Não fazem parte dos resultados do TCC; estão preservados como referência de
modelagem. Cada correção está marcada com `[corrigido]` no código, e a lista
completa dos 10 defeitos está no `README.md` — o principal era
`minimax(...) == True` comparando uma **tupla** com `True`, o que é sempre
falso e fazia com que nenhum dos dois ramos recursivos executasse.

```bash
python legado_guloso/reducao.py                      # só constrói o grafo
python legado_guloso/jogo.py --jogador nenhum --k 3  # IA × IA, Alice vence
python legado_guloso/jogo.py --jogador nenhum --k 2  # Bob vence
```

---

## 16. O que fazer em seguida

Em ordem de valor por custo:

1. **P₁₇** — 6 h, 48 GB. Testa `χ_hg(P₁₇) = 9`. É o teste da conjectura dos
   caminhos, que ficou frágil depois que a dos ciclos caiu.
2. **C₁₈** — 16 h, 182 GB sem simetria. Testa `χ_hg(C₁₈) = 10`, ou seja, se a
   alternância 3,2,3,2,3 continua.
3. **Checkpoint** — sem isso, runs de mais de um dia não sobrevivem à fila.
4. **PyPy** — uma tarde, 5–15×, multiplicativo com tudo.
5. **Outras classes de grafo.** O motor aceita **qualquer** grafo do NetworkX
   com vértices `0..n-1`. Sales *et al.* também estudam **estrelas**, então há
   base de comparação. Valores já conferidos: estrela `K₁,₃` → 4; árvore
   binária de 7 vértices → 5; `K₄` → 4.

   ```python
   import networkx as nx, jch
   G = nx.star_graph(5)
   print(jch.alice_vence(G, k=6))
   ```

   Só os automorfismos e o layout do desenho são específicos de `P_n`/`C_n`;
   para outra classe, passe `autos=None` — perde-se a canonização, mas o
   resultado continua exato.

---

## 17. Mapa para o TCC

### Objetivos específicos (Seção 2.2 do TCC I)

| Objetivo | Onde está |
| --- | --- |
| 1. Revisar literatura e limites teóricos | Capítulo 4 do TCC I; `limites_teoricos()` implementa as Eq. 4.1/4.2 |
| 2. Modelagem com distância 2 e unicidade de pares em `P_n`/`C_n` | `EstadoJCH` (§6.1–6.4) |
| 3. Minimax + Alfa-Beta determinando com exatidão o menor `k` | `_alfa_beta`, `numero_cromatico_harmonico_de_jogo` (§6.5–6.6) |
| 4. Python com NetworkX | todo o projeto |
| 5. Baterias variando `n`, coletando valores exatos | `experimentos.py`, `resultados.csv` (§2) |

### Seções da metodologia

| Seção | Implementação |
| --- | --- |
| 5.1 Modelagem do ambiente | `EstadoJCH`: topologia estática, coloração parcial, rastreamento de pares |
| 5.2 Busca adversarial | `_alfa_beta`; o gancho heurístico é `liberdade()` |
| 5.3 Implementação | Python + NetworkX |
| 5.4 Experimentos e avaliação | `experimentos.py`; métricas de nós, podas e tempo |

### Um desvio a declarar na monografia

A Seção 5.2 propõe **limite de profundidade com função de avaliação heurística
nas folhas**. Isso não foi implementado, e de propósito: uma busca truncada
devolve estimativa, não o valor exato — exatamente o que o objetivo geral pede.

O desvio é na direção certa (abrir mão do mecanismo proposto para entregar o
resultado proposto), mas precisa de um parágrafo explicando a escolha. É
inclusive um achado: para este problema, a poda heurística não serve ao
objetivo.

### Material de monografia que já existe

Além dos valores de χ_hg, há três **resultados negativos medidos** (§8) que
costumam faltar em TCCs e respondem perguntas de banca: a heurística *killer*
piora, a ordenação de jogadas não se paga, e a paralelização degrada o
desempenho por competir com a tabela de transposição. Todos com números.

E uma retificação metodológica que vale narrar: a primeira conjectura para
ciclos, `⌊(n+11)/3⌋`, ajustava 6 pontos e **foi derrubada pelo primeiro ponto
novo** (C₁₅ = 9, previsto 8). A conjectura corrigida, `⌊2n/5⌋+3`, já resistiu a
três pontos novos. Mostrar esse ciclo — conjecturar, testar, refutar, reformular
— é mais forte do que apresentar só a fórmula final.
