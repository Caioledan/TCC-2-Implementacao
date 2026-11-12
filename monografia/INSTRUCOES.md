# Como aplicar no Overleaf

Os arquivos desta pasta espelham a estrutura do seu projeto. Siga na ordem.

---

## 1. Arquivos para SUBSTITUIR por completo

Abra cada arquivo no Overleaf, apague o conteúdo e cole o novo.

| Arquivo no Overleaf | Arquivo aqui | O que mudou |
| --- | --- | --- |
| `2-textuais/6-resultados.tex` | mesmo nome | **novo** — estava vazio |
| `2-textuais/7-conclusao.tex` | mesmo nome | **novo** — estava vazio |
| `2-textuais/5-metodologia.tex` | mesmo nome | tempo verbal, reduções, justificativa do desvio |
| `1-pre-textuais/resumo.tex` | mesmo nome | tempo verbal + resultados obtidos |
| `1-pre-textuais/abstract.tex` | mesmo nome | idem, em inglês |

---

## 2. Arquivo para CRIAR

| Criar no Overleaf | Arquivo aqui |
| --- | --- |
| `3-pos-textuais/apendices/jch.tex` | mesmo nome |

É o apêndice com o código real do resolvedor, gerado direto do `jch.py` (oito
listagens). Substitui os três apêndices antigos, que continham o código do
*jogo de coloração gulosa* e da redução POS-CNF — outro problema, não o JCH.

---

## 3. Substituição PARCIAL na introdução

**Não substitua o `1-introducao.tex` inteiro.** O arquivo
`2-textuais/1-introducao-TRECHO-FINAL.tex` contém apenas os parágrafos finais.

No original, localize o parágrafo que começa com:

> *"Neste trabalho, visa-se computar os valores exatos..."*  (por volta da linha 434)

e substitua **dele até o fim do parágrafo "O presente documento está
estruturado..."** (por volta da linha 452) pelo conteúdo do arquivo, ignorando
o cabeçalho de comentário.

Todo o resto da introdução — contextualização, regras do JCH, notação
`A(v,c)`/`B(v,c)`, o exemplo em `P_4` com as figuras TikZ e o parágrafo da
Equação `eq:bounds-path-cycle` — permanece como está.

---

## 4. Alterações no `documento.tex`

### 4.1 Descomentar os dois capítulos (linhas ~128–129)

Hoje está:

```latex
	%\input{2-textuais/6-resultados}
	%\input{2-textuais/7-conclusao}
```

Trocar por:

```latex
	\input{2-textuais/6-resultados}
	\input{2-textuais/7-conclusao}
```

**Sem isso os dois capítulos novos não aparecem no PDF.**

### 4.2 Trocar os apêndices (linhas ~135–137)

Hoje está:

```latex
		\input{3-pos-textuais/apendices/reducao}
		\input{3-pos-textuais/apendices/minimax}
		\input{3-pos-textuais/apendices/jogo}
```

Trocar por:

```latex
		\input{3-pos-textuais/apendices/jch}
```

Os três antigos estão com todas as linhas comentadas, então hoje não produzem
nada no PDF de qualquer forma.

---

## 5. Dois problemas pré-existentes a corrigir

Encontrados ao conferir as citações contra o `referencias.bib`:

**`frank1982` não existe no `.bib`.** É citado na introdução,
em `\cite{frank1982,hopcroft1983}`. Ou acrescente a entrada, ou remova a chave.

**`DIESTEL2017` em maiúsculas.** O `.bib` define `diestel2017`; o texto usa as
duas grafias. Chaves BibTeX são sensíveis a maiúsculas, então a versão em
caixa alta não resolve. Padronize para `diestel2017`.

---

## 6. Conferência final

Depois de aplicar tudo, confira no PDF compilado:

- [ ] Os capítulos 6 e 7 aparecem no sumário
- [ ] O apêndice com o código do `jch.py` aparece
- [ ] Nenhuma referência saiu como `??`
- [ ] Nenhuma citação saiu como `[?]`
- [ ] As quatro tabelas novas couberam na largura da página

As tabelas usam `\UFCtab` e `booktabs`, já presentes no preâmbulo. Se alguma
estourar a margem, reduza o `\tabcolsep` indicado no início de cada uma.

---

## O que ainda falta (não incluído aqui)

**O capítulo 5 perdeu a seção de Cronograma.** Era planejamento de TCC I e
normalmente não vai na versão final. Se o seu orientador quiser mantê-la, o
texto original está preservado no zip que você exportou.

**O Capítulo 3 (Fundamentação) não foi revisado.** Vale acrescentar uma seção
sobre tabela de transposição, que é central no método e hoje não aparece na
base teórica.

**A Figura do exemplo de árvore Minimax** (`figuras/MiniMaxTree.png`) está
comentada na introdução. Pode valer reativá-la na Fundamentação.

**`\chi_{hg}(P_{17})`** continua em aberto; a Seção 6.5 o aponta como o teste
decisivo da conjectura dos caminhos.
