---
name: avaliar-llm
---

# Avaliar mudança em sistema de LLM

Responde uma pergunta e só ela: **a mudança melhorou, piorou, ou a diferença está
dentro do ruído?**

Execute os seis passos na ordem. O passo 5 é o que separa avaliação de opinião —
não pule.

Termos em `GLOSSARY.md`. Escolha de métrica em `REFERENCE.md`. Caso completo em
`EXAMPLES.md`.

---

## 1. Fixar a pergunta

Escreva `avaliacao/pergunta.md` com quatro linhas:

- **O que mudou** — prompt, modelo, chunking, temperatura, ferramenta
- **Qual decisão depende disso** — mergear, subir para produção, reverter
- **O que faria rejeitar** — o limite definido agora, não depois
- **Variantes** — nomes curtos, ex.: `atual` e `prompt-curto`

Se nenhuma decisão depende do resultado, **pare e diga isso**. Sem decisão, medir
é passatempo caro.

## 2. Congelar o conjunto

O conjunto vive em `avaliacao/conjunto.jsonl`, uma linha por caso:

```json
{"id": "cx-014", "entrada": "...", "criterio": "...", "origem": "reclamação real"}
```

Regras:

- **Mínimo de 30 casos.** Abaixo disso, nenhum resultado sobrevive ao passo 5.
- **Casos de falha real primeiro.** Bug reportado vale mais que caso inventado.
- **Inclua os difíceis**: ambíguos, adversariais, fora de escopo. Conjunto só com
  caso fácil dá 100% e não mede nada.
- **Nunca use casos que serviram para ajustar o prompt.** Isso é contaminação e o
  resultado mente.

Depois valide e congele:

```bash
python scripts/montar_conjunto.py avaliacao/conjunto.jsonl
```

O script recusa duplicata, campo faltando e conjunto pequeno, e grava o hash em
`avaliacao/conjunto.lock`. **Se o conjunto mudar entre variantes, a comparação
está inválida** — o script detecta e aborta.

## 3. Escolher as métricas antes de rodar

Escreva `avaliacao/metricas.md` com as métricas escolhidas **e o motivo de cada
uma**. Consulte `REFERENCE.md`, que diz o que cada métrica mede e onde ela mente.

Escolher métrica depois de ver o resultado é escolher o teste depois de ver o
dado. Se o arquivo não existir, o passo 4 recusa rodar.

Sempre inclua, além das métricas de qualidade:

- **custo por caso** e **latência p95** — melhora que triplica o custo é uma
  escolha de negócio, não um ganho
- **taxa de formato inválido** — resposta que não parseia é falha, não nota baixa

## 4. Rodar as variantes

```bash
python scripts/rodar_avaliacao.py --variante atual --repeticoes 3
python scripts/rodar_avaliacao.py --variante prompt-curto --repeticoes 3
```

- **Mesmo conjunto, mesmo modelo de juiz, mesmo esforço** para todas as variantes
- **No mínimo 3 repetições por variante.** Nos modelos atuais `temperature` foi
  removido da API — não dá para "fixar a semente" e obter a mesma saída duas
  vezes. A variância não é evitável, então precisa ser medida: sem repetição, o
  passo 5 não tem contra o que comparar
- As saídas cruas vão para `avaliacao/execucoes/`. Não edite: são a prova

Se uma variante falhar no meio, **rode-a inteira de novo**. Execução parcial
enviesa o placar em favor dos casos que passaram.

## 5. Comparar contra o ruído

```bash
python scripts/comparar.py --base atual --candidata prompt-curto
```

O script reamostra por bootstrap e devolve, para cada métrica, a diferença com
intervalo de confiança.

Leia assim:

- **Intervalo inteiro acima de zero** → melhora sustentada
- **Intervalo inteiro abaixo de zero** → piora sustentada
- **Intervalo cruzando zero** → **dentro do ruído**; a mudança não fez diferença
  mensurável com esse conjunto

O terceiro caso é o mais comum. Reportá-lo como melhora é o erro que este processo
existe para impedir.

O script também lista as **regressões**: casos que passavam na base e falharam na
candidata. Média que sobe com regressão embaixo é troca, não ganho — e quem decide
se a troca vale é quem lê o relatório, não a skill.

## 6. Emitir o veredito

Escreva `avaliacao/relatorio.md` com esta estrutura, nesta ordem:

1. **Veredito em uma frase** — uma de: melhorou / piorou / dentro do ruído /
   melhorou em X e regrediu em Y
2. **Placar por métrica**, com intervalo de confiança
3. **Regressões**, uma por linha, com o id do caso
4. **Custo e latência** das duas variantes
5. **O que este conjunto não cobre** — a limitação honesta que impede alguém de
   generalizar demais o resultado

Se o veredito for "dentro do ruído", a recomendação padrão é **manter a variante
mais barata**, não a de média mais alta.

---

## Quando este processo não se aplica

- **Mudança que não altera saída** (refatoração, cache): não avalie, teste
- **Conjunto com menos de 30 casos e sem como crescer**: rode assim mesmo, mas
  escreva no relatório que o resultado é indicativo e não conclusivo
- **Não existe critério de acerto verificável**: resolva isso antes; avaliação sem
  critério vira concurso de beleza
