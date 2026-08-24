# Métricas: o que cada uma mede e onde mente

Consultado no passo 3, antes de rodar. Escolha as métricas pelo formato da
resposta, não pelo que é fácil de calcular.

---

## Escolha rápida

| A resposta é... | Use | Não use |
| --- | --- | --- |
| Uma classe (sim/não, categoria) | Acurácia + F1 por classe | Média simples se as classes forem desbalanceadas |
| Um campo extraído (CPF, data, valor) | Exatidão após normalizar | Similaridade textual |
| JSON com formato fixo | Validade do esquema + exatidão campo a campo | Comparar a string inteira |
| Texto livre com resposta única possível | Juiz com rubrica | BLEU/ROUGE |
| Texto livre sem resposta única | Juiz com rubrica + comparação em par | Qualquer métrica automática de sobreposição |
| Resposta de RAG | Groundedness + recall@k, medidos separado | Só a nota final |

---

## Resposta fechada

**Exatidão** — fração de casos em que a saída bate com o esperado.

Normalize antes de comparar: espaço, caixa, acento, formato de data, `1000` contra
`1.000,00`. Sem normalizar, você mede formatação e chama de acerto.

**F1 por classe** — quando as classes são desbalanceadas.

*Onde mente:* acurácia num conjunto com 95% de uma classe fica em 95% respondendo
sempre a mesma coisa. Se as classes são desiguais, reporte F1 por classe, e a
matriz de confusão junto.

---

## Texto livre

**BLEU e ROUGE** medem sobreposição de palavras com uma resposta de referência.

*Onde mentem:* em resposta livre, quase sempre. Duas respostas corretas com
palavras diferentes recebem nota baixa; uma resposta errada que reaproveita o
vocabulário da referência recebe nota alta. **Só use quando a saída é uma
reformulação próxima do texto de origem** — resumo extrativo, tradução. Para
resposta gerada, use juiz.

**Similaridade de embedding** — coseno entre a resposta e a referência.

*Onde mente:* mede assunto, não correção. "O prazo é 30 dias" e "O prazo é 60
dias" ficam altíssimos no coseno e são respostas opostas. Serve para agrupar e
achar duplicata, não para dizer se acertou.

---

## Juiz de LLM

Use quando não existe uma resposta única e o critério é qualitativo.

### Rubrica

Escreva antes de rodar, com níveis observáveis:

```
3 — responde a pergunta, usa só informação do contexto, sem inventar
2 — responde, mas adiciona informação que não está no contexto
1 — não responde ou responde outra coisa
0 — contradiz o contexto
```

*Onde mente uma rubrica ruim:* "a resposta é boa?" produz notas que variam a cada
execução e não sobrevivem ao passo 5.

### Vieses conhecidos e como reduzir

| Viés | O que é | Mitigação |
| --- | --- | --- |
| Posição | Prefere a primeira resposta apresentada | Alterne a ordem entre execuções e some |
| Verbosidade | Prefere a resposta mais longa | Peça a justificativa antes da nota; registre o tamanho junto do placar |
| Autopreferência | Prefere a saída do próprio modelo | Use como juiz um modelo diferente do avaliado |
| Formato | Prefere marcadores e negrito | Padronize o formato das duas variantes antes de julgar |

### Comparação em par

Em vez de nota absoluta, mostre as duas respostas e pergunte qual é melhor. É mais
estável que nota — o juiz erra menos comparando que pontuando —, mas exige
alternar a ordem por causa do viés de posição.

### Antes de confiar no juiz

Rotule 20 casos à mão e meça a concordância entre você e o juiz. Concordância
baixa significa que você está avaliando o juiz, não o sistema. Este passo custa
uma hora e evita semanas de conclusão errada.

---

## RAG

Meça as duas metades **separadamente**, senão você não sabe qual quebrou.

**Recall@k** — em que fração dos casos o trecho certo apareceu entre os k
primeiros. Mede só a busca.

**MRR** — a posição média do primeiro trecho certo. Distingue "veio em primeiro"
de "veio em décimo", que o recall@10 trata igual.

**Groundedness** — a resposta se apoia nos trechos recuperados? Julgue com juiz,
dando a ele **só o contexto e a resposta**, sem a resposta de referência.

*A combinação que engana:* nota final alta com groundedness baixa significa que o
modelo acertou de memória, não pelo seu RAG. Funciona hoje e quebra quando a
pergunta sair do que ele memorizou.

---

## Sempre reporte

**Custo por caso** — some os tokens de entrada e saída. Ganho de 2 pontos que
triplica a conta é decisão de negócio, e quem decide precisa do número.

**Latência p95** — a média esconde a cauda, e é a cauda que o usuário sente.

**Taxa de formato inválido** — resposta que não parseia é falha, não nota baixa.
Contar como zero na média mistura duas coisas diferentes.

**Taxa de recusa** — quantas vezes o modelo se negou a responder. Recusa a mais é
regressão silenciosa: a média de qualidade pode até subir, porque os casos
difíceis saíram da conta.

---

## Armadilhas que invalidam a avaliação inteira

**Conjunto que muda entre variantes.** Comparar A no conjunto v1 com B no v2 não
compara nada. O `conjunto.lock` existe para impedir isso.

**Contaminação.** Caso usado para ajustar o prompt e depois usado para medir. O
número fica bom e não significa nada.

**Uma execução só.** Sem repetição não há como saber se a diferença é maior que a
variação do modelo consigo mesmo. E não adianta tentar contornar fixando a
temperatura: nos modelos atuais o parâmetro foi removido da API — mandá-lo
devolve 400. A saída varia entre execuções por construção; a única defesa é
repetir e medir a variação.

**Escolher a métrica depois de ver o resultado.** Rodar cinco métricas e reportar a
que ficou melhor é o mesmo que escolher o teste depois de ver o dado.

**Parar de rodar quando o número ficou bom.** Se o critério de parada é o
resultado, não é medição.
