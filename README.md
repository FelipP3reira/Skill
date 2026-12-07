# avaliar-llm

A skill that answers a single question: **did the prompt change make things better, worse, or is the difference within the noise?**

Written in the format of the *writing-great-skills* guide by Matt Pocock.

```
avaliar-llm/
  SKILL.md          the 6-step process
  REFERENCE.md      metrics and where each one lies
  EXAMPLES.md       a complete case, runnable at no cost
  GLOSSARY.md       vocabulary
  scripts/          validation, execution and comparison
  exemplo/          a 30-case set, in dry-run mode (no cost)
```

## Install

```bash
cp -r avaliar-llm ~/.claude/skills/
pip install anthropic pytest
```

Then run `/avaliar-llm` in any conversation.

---

## Why a skill, and not a prompt

The guide puts it this way: **the purpose of a skill is to remove nondeterminism from a stochastic system.** The core virtue is predictability — the agent follows the same process every time.

LLM evaluation is where the lack of that predictability costs the most. Asking an agent with no process "is this prompt better?" produces, on every run, a different set of cases, a different metric and a verdict built to please. None of those runs is comparable to the previous one — which is exactly what an evaluation needs to be.

The skill fixes the process and, more importantly, **closes the easy exits**:

| Tempting shortcut | What the process does |
| --- | --- |
| Choosing the metric after seeing the result | Step 4 refuses to run without `metricas.md` |
| Tweaking the set between one variant and another | The hash in `conjunto.lock` aborts the run |
| Running once and calling it a measurement | Fewer than 3 repetitions is blocked |
| Reporting an improvement when the mean went up by luck | The bootstrap returns an interval, and "within the noise" is a legitimate verdict |
| Celebrating the mean and ignoring what got worse | Regressions are listed case by case |

None of these five is a matter of style. They are the five common ways to produce a number that looks rigorous and isn't.

## The invocation decision

**User-invoked.** `SKILL.md` has `name` in the frontmatter and no `description` — the model doesn't see it and won't trigger it on its own. Only you invoke it, by name.

Three reasons:

**Every run spends real money.** N cases × M variants × judge calls. A skill that fires on its own because someone wrote "I think it improved" and burns through the budget is a defect, not a feature.

**Evaluating is a deliberate act**, tied to a decision — merge, ship, revert. It isn't an ambient capability the agent should offer in the middle of another task.

**The context cost disappears.** A model-invoked skill pays for its description in every conversation, forever. Here that cost is zero.

### What I considered and discarded

A second, tiny, model-invoked skill whose only job would be to say "it looks like you changed a prompt — worth running `/avaliar-llm`". It gains discoverability, which is the real weak point of user-invoked skills: a skill you forget exists is useless.

I discarded it for two reasons. The first is the context cost in every conversation, paid to save a reminder. The second is more decisive: a trigger like that is right when the prompt is in the diff, and wrong when the change was in chunking, in the model or in the temperature — which is half the cases. A reminder that only works half the time teaches you to ignore it.

**If you notice you forget to run it**, the fix is an alias in the PR workflow, not a skill.

### How to tell the choice is wrong

If you notice you run `/avaliar-llm` every time you touch a prompt, without exception, then discoverability has stopped being a problem and the automatic trigger becomes worth the context. At that point, add the `description` — it's one line.

---

## About the pruning

The guide says to hunt for no-ops: **every sentence that doesn't change the agent's behavior goes.** That was the cutting criterion for everything in `SKILL.md`.

Left out, for example: an explanation of what evaluation is, the history of LLM-as-judge, a justification for why measuring matters. None of that changes what the agent does in the next step.

And the long details went into the supporting files — `SKILL.md` keeps the process, and `REFERENCE.md` is only read when step 3 needs it. This is the guide's progressive disclosure: context paid at the moment of use, not before.

---

## Trade-offs accepted

**The judge is an LLM, and LLMs make mistakes.** That's why `REFERENCE.md` includes the bias table and tells you to hand-label 20 cases to measure agreement before trusting the judge. The skill doesn't hide that this step exists.

The default judge is **Haiku 4.5**, from a different family than the model usually being evaluated. This isn't about saving money: a model tends to prefer its own output, and using the same one on both sides measures that preference together with quality. When the judge and the variant coincide, the script warns you. Being cheaper is a consequence.

**The bootstrap assumes the cases are representative.** If the set doesn't cover a type of input, no confidence interval will warn you. That's why step 6 requires the "what this set does not cover" section — the limitation is declared by whoever writes it, not computed.

**The 30-case minimum warns instead of blocking.** A small set still indicates direction; it just doesn't support a conclusion. Blocking would push people to invent cases to reach 30, which is worse than measuring with 12 and saying it's 12.

**The example is simulated, and says so all the time.** The scores in `exemplo/` come from a profile declared in `variantes.json`, not from a model — so the whole process can be exercised for free, with noise and regressions similar to real ones. Every run prints `ENSAIO SIMULADO` (simulated dry run), and the recorded response starts with the same notice. Deleting the `ensaio` block makes the same command call the real API.

**Model output can't be pinned down.** In current models `temperature` has been removed from the API. Run-to-run variance can't be avoided — only measured. That's why 3 repetitions is a floor, not a recommendation.

---

## Tests

```bash
cd avaliar-llm/scripts && python -m pytest test_comparar.py
```

18 tests, concentrated where a mistake is expensive: the statistics. A bug there doesn't visibly break anything — it produces a wrong conclusion that looks rigorous. The cases cover identical variants with noise (must come out as a tie), a real improvement, a real regression, a small set widening the interval, and reproducibility with the same seed.
