# avaliar-llm

Uma skill que responde uma pergunta só: **a mudança no prompt melhorou, piorou, ou
a diferença está dentro do ruído?**

Escrita no formato do guia *writing-great-skills*, do Matt Pocock.

```
avaliar-llm/
  SKILL.md          o processo em 6 passos
  REFERENCE.md      métricas e onde cada uma mente
  EXAMPLES.md       caso completo, rodável sem custo
  GLOSSARY.md       vocabulário
  scripts/          validação, execução e comparação
  exemplo/          conjunto de 30 casos, em modo de ensaio (sem custo)
```

## Instalar

```bash
cp -r avaliar-llm ~/.claude/skills/
pip install anthropic pytest
```

Depois, `/avaliar-llm` em qualquer conversa.

---

## Por que uma skill, e não um prompt

O guia coloca assim: **o propósito de uma skill é tirar determinismo de um sistema
estocástico.** A virtude central é previsibilidade — o agente segue o mesmo
processo toda vez.

Avaliação de LLM é onde essa falta mais custa. Pedir "esse prompt ficou melhor?"
para um agente sem processo produz, a cada execução, um conjunto de casos
diferente, uma métrica diferente e um veredito construído para agradar. Nenhuma
dessas execuções é comparável com a anterior — que é justamente o que uma
avaliação precisa ser.

A skill fixa o processo e, mais importante, **fecha as saídas fáceis**:

| Atalho tentador | O que o processo faz |
| --- | --- |
| Escolher a métrica depois de ver o resultado | O passo 4 recusa rodar sem `metricas.md` |
| Ajustar o conjunto entre uma variante e outra | O hash em `conjunto.lock` aborta a execução |
| Rodar uma vez e chamar de medição | Menos de 3 repetições é bloqueado |
| Reportar melhora quando a média subiu por sorte | O bootstrap devolve intervalo, e "dentro do ruído" é um veredito legítimo |
| Comemorar a média e ignorar quem piorou | As regressões são listadas caso a caso |

Nenhum desses cinco é opinião sobre estilo. São os cinco jeitos comuns de produzir
um número que parece rigoroso e não é.

---

## A decisão de invocação

**User-invoked.** O `SKILL.md` tem `name` no frontmatter e **não tem
`description`** — o modelo não a vê e não a aciona sozinho. Só você invoca, pelo
nome.

Três razões:

**Cada execução gasta dinheiro de verdade.** N casos × M variantes × chamadas do
juiz. Uma skill que dispara sozinha porque alguém escreveu "acho que melhorou" e
queima orçamento é um defeito, não um recurso.

**Avaliar é um ato deliberado**, preso a uma decisão — mergear, subir, reverter.
Não é capacidade ambiente que o agente deva oferecer no meio de outra tarefa.

**O custo de contexto some.** Uma skill model-invoked paga a descrição em toda
conversa, para sempre. Aqui esse custo é zero.

### O que eu considerei e descartei

Uma segunda skill minúscula, model-invoked, cujo único trabalho seria dizer
"parece que você mudou um prompt — vale rodar `/avaliar-llm`". Ganha descoberta,
que é o ponto fraco real do user-invoked: skill que você esquece que existe não
serve para nada.

Descartei por dois motivos. O primeiro é o custo de contexto em toda conversa, para
salvar uma lembrança. O segundo é mais decisivo: um gatilho desses acerta quando o
prompt está no diff, e erra quando a mudança foi no chunking, no modelo ou na
temperatura — que são metade dos casos. Um lembrete que só funciona metade das
vezes ensina a ignorá-lo.

**Se você perceber que esquece de rodar**, o conserto é um alias no fluxo de PR,
não uma skill.

### Como saber que a escolha está errada

Se você reparar que roda `/avaliar-llm` toda vez que mexe em prompt, sem exceção,
a descoberta deixou de ser problema e o gatilho automático passa a valer o
contexto. Aí adicione a `description` — é uma linha.

---

## Sobre a poda

O guia manda caçar no-ops: **toda frase que não muda o comportamento do agente
sai.** Foi o critério de corte de tudo que está no `SKILL.md`.

Ficou de fora, por exemplo: explicação do que é avaliação, história de LLM-as-judge,
justificativa de por que medir importa. Nada disso muda o que o agente faz no passo
seguinte.

E os detalhes longos foram para os arquivos de apoio — o `SKILL.md` fica com o
processo, e `REFERENCE.md` só é lido quando o passo 3 precisa dele. É a
divulgação progressiva do guia: contexto pago no momento do uso, não antes.

---

## Trade-offs assumidos

**O juiz é um LLM, e LLM erra.** Por isso o `REFERENCE.md` traz a tabela de vieses
e manda rotular 20 casos à mão para medir a concordância antes de confiar no juiz.
A skill não esconde que essa etapa existe.

O juiz padrão é **Haiku 4.5**, de família diferente do modelo normalmente
avaliado. Não é economia: um modelo tende a preferir a própria saída, e usar o
mesmo dos dois lados mede essa preferência junto com a qualidade. Quando o juiz e
a variante coincidem, o script avisa. Sair mais barato é consequência.

**O bootstrap assume que os casos são representativos.** Se o conjunto não cobre um
tipo de entrada, nenhum intervalo de confiança avisa. É por isso que o passo 6
exige a seção "o que este conjunto não cobre" — a limitação é declarada por quem
escreve, não calculada.

**O mínimo de 30 casos avisa em vez de bloquear.** Conjunto pequeno ainda indica
direção; só não sustenta conclusão. Bloquear empurraria as pessoas a inventar casos
para chegar a 30, o que é pior que medir com 12 e dizer que são 12.

**O exemplo é simulado, e diz isso o tempo todo.** As notas de `exemplo/` saem de
um perfil declarado em `variantes.json`, não de um modelo — assim o processo
inteiro pode ser exercitado de graça, com ruído e regressão parecidos com os
reais. Toda execução imprime `ENSAIO SIMULADO` e a resposta gravada começa com o
mesmo aviso. Apagar o bloco `ensaio` faz o mesmo comando chamar a API de verdade.

**Não dá para fixar a saída do modelo.** Nos modelos atuais `temperature` foi
removido da API. A variância entre execuções não é evitável — só mensurável. É
por isso que 3 repetições é piso, e não recomendação.

---

## Testes

```bash
cd avaliar-llm/scripts && python -m pytest test_comparar.py
```

18 testes, concentrados onde um erro sai caro: a estatística. Um bug ali não quebra
nada visivelmente — produz uma conclusão errada com cara de rigor. Os casos
cobrem variantes iguais com ruído (tem que dar empate), melhora real, piora real,
conjunto pequeno alargando o intervalo, e reprodutibilidade com a mesma semente.
