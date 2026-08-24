# Glossário

Vocabulário usado pela skill. Os termos aparecem em português no `SKILL.md`; o
nome em inglês está aqui porque é como você vai encontrar na literatura.

---

**Conjunto de avaliação** *(eval set)*
O conjunto congelado de casos usado para medir. Cada caso tem uma entrada e um
critério de acerto. Não é conjunto de treino — nada é ajustado nele; ele só mede.

**Caso**
Uma linha do conjunto: entrada, critério e a origem (de onde veio esse caso).
Casos vindos de falhas reais valem mais que casos inventados.

**Variante**
Uma das configurações sendo comparadas: prompt A contra prompt B, modelo antigo
contra novo, chunk de 500 contra 1000. A avaliação sempre compara variantes, nunca
mede uma sozinha — número isolado não responde "melhorou".

**Execução** *(run)*
Uma passada completa de uma variante sobre o conjunto inteiro. Como o modelo é
estocástico, a mesma variante rodada duas vezes dá resultados diferentes; por isso
o processo exige várias execuções.

**Juiz** *(LLM-as-judge)*
Um LLM avaliando a saída de outro segundo uma rubrica. Serve quando não existe
resposta única certa. Tem vieses conhecidos — ver `REFERENCE.md`.

**Rubrica**
O critério que o juiz aplica, escrito antes de rodar. Rubrica vaga ("a resposta é
boa?") produz nota que não significa nada.

**Regressão**
Caso que passava na variante antiga e parou de passar na nova. A média pode subir
enquanto regressões acontecem — por isso o processo lista os casos, não só o
placar.

**Dentro do ruído**
Quando a diferença entre duas variantes é menor que a variação da mesma variante
consigo mesma. É um resultado legítimo e o mais frequente: significa que a mudança
não fez diferença mensurável.

**Bootstrap**
Reamostrar os resultados com reposição, milhares de vezes, para estimar quanto a
métrica variaria se o conjunto fosse outro. É como a skill diz "essa diferença é
real" sem assumir que os dados têm distribuição normal.

**Intervalo de confiança**
A faixa onde a diferença verdadeira provavelmente está. Se a faixa cruza o zero, a
mudança pode ter sido para pior — não dá para afirmar melhora.

**Groundedness** *(fidelidade ao contexto)*
Em RAG: se a resposta se apoia nos trechos recuperados ou se o modelo inventou.
Resposta certa por acaso, sem apoio no contexto, é falha de RAG mesmo estando
correta.

**Recall@k**
Em RAG: em que fração dos casos o trecho certo apareceu entre os k primeiros
recuperados. Mede a busca, não a geração — separar os dois é o que diz qual metade
do sistema quebrou.

**Contaminação**
Quando um caso do conjunto de avaliação já apareceu no treino do modelo, ou quando
o mesmo caso foi usado para ajustar o prompt. O resultado fica bom e não significa
nada.

**Viés de posição**
Tendência do juiz de preferir a primeira (ou a última) resposta apresentada,
independente da qualidade. Mitigado alternando a ordem.

**Viés de verbosidade**
Tendência do juiz de preferir a resposta mais longa. Mitigado pedindo justificativa
antes da nota e registrando o tamanho junto com o placar.
