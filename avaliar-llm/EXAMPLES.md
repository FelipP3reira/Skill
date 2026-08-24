# Caso completo

Um ensaio do processo inteiro, com o provedor falso — sem rede e sem custo. Os
arquivos estão em `exemplo/avaliacao/` e podem ser rodados como estão.

**A pergunta:** encurtar o prompt do atendimento de "responda em até 3 frases"
para "responda em 1 frase" piora a qualidade o bastante para não valer a economia?

---

## Os arquivos

`avaliacao/conjunto.jsonl` — 30 casos, um por linha:

```json
{"id": "cx-001", "entrada": "Qual o prazo de garantia?", "criterio": "cita 90 dias", "origem": "reclamacao real"}
```

`avaliacao/variantes.json` — o que está sendo comparado:

```json
{
  "atual":        { "modelo": "claude-opus-5", "sistema": "Voce e o atendimento. Responda em ate 3 frases.", "esforco": "high" },
  "prompt-curto": { "modelo": "claude-opus-5", "sistema": "Responda em 1 frase.",                            "esforco": "high" }
}
```

`avaliacao/rubrica.md` — o critério do juiz, escrito antes de rodar:

```
3 - responde a pergunta e atende o criterio, sem inventar
2 - responde, mas adiciona informacao que nao foi pedida
1 - nao responde ou responde outra coisa
0 - contradiz o criterio
```

`avaliacao/metricas.md` — as métricas e o porquê de cada uma. Sem este arquivo, o
passo 4 recusa rodar.

---

## Rodando

```bash
python scripts/montar_conjunto.py exemplo/avaliacao/conjunto.jsonl
python scripts/rodar_avaliacao.py --variante atual        --pasta exemplo/avaliacao --falso
python scripts/rodar_avaliacao.py --variante prompt-curto --pasta exemplo/avaliacao --falso
python scripts/comparar.py --base atual --candidata prompt-curto --pasta exemplo/avaliacao/execucoes
```

Tire o `--falso` para chamar a API de verdade. Só isso muda.

## A saída

```
prompt-curto contra atual
==================================================
casos comparados: 30

nota media  atual: 2.000
nota media  prompt-curto: 2.000

diferenca: +0.000 (intervalo 95%: +0.000 a +0.000)
VEREDITO: DENTRO DO RUIDO

A mudanca nao fez diferenca mensuravel com este conjunto.
Recomendacao padrao: fique com a variante mais barata.

regressoes: 0

custo e latencia
  atual: US$ 0.0185 | p95 5ms | 0 sem nota | 0 falhas
  prompt-curto: US$ 0.0162 | p95 5ms | 0 sem nota | 0 falhas
```

O provedor falso devolve a mesma resposta para tudo, então o veredito de empate é
o esperado — é o **teste nulo** do processo: se ele acusasse melhora aqui, estaria
quebrado.

---

## Os três portões, em ação

O processo recusa rodar quando alguma condição invalidaria o resultado. Vale
provocar cada um para ver a mensagem:

**Sem escolher as métricas antes** (apague `metricas.md`):

```
Nao posso rodar: escreva avaliacao/metricas.md antes de rodar (passo 3):
quais metricas e por que cada uma. Consulte REFERENCE.md.
```

**Conjunto alterado depois de congelado** (acrescente uma linha ao `.jsonl`):

```
Nao posso rodar: o conjunto mudou depois de congelado. Comparar execucoes
feitas em conjuntos diferentes nao compara nada. Congele de novo e refaca
TODAS as variantes.
```

**Menos de três repetições:**

```
Menos de 3 repeticoes nao mostra a variancia do proprio modelo, e sem ela
o passo 5 nao tem contra o que comparar.
```

---

## Aplicando ao Chatbot com RAG

Para avaliar um sistema de RAG, o conjunto ganha uma coluna e a medição vira duas:

```json
{"id": "rag-007", "entrada": "Qual o prazo de garantia?", "criterio": "cita 90 dias", "trecho_esperado": "clausula-5.2", "origem": "reclamacao real"}
```

- **Recall@k** sobre `trecho_esperado` mede a busca
- **Groundedness** julgada com o contexto e a resposta, sem a referência, mede a
  geração

Medir só a nota final esconde qual metade quebrou. E a combinação que mais engana
é nota alta com groundedness baixa: o modelo acertou de memória, não pelo seu RAG
— funciona hoje e quebra quando a pergunta sair do que ele memorizou.
