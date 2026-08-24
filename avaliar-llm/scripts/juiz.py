"""Juiz de LLM: aplica a rubrica a uma resposta e devolve a nota.

Duas escolhas de desenho que vêm direto do REFERENCE.md:

- pede a justificativa ANTES da nota, o que reduz o viés de verbosidade;
- devolve `None` quando a saída do juiz não parseia, em vez de chutar zero —
  falha de formato é uma categoria própria, não uma nota baixa.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from provedor import FalhaDoProvedor, Provedor

INSTRUCAO = """Você avalia respostas segundo uma rubrica. Não reescreva a resposta.

Rubrica:
{rubrica}

Responda SOMENTE com um objeto JSON, nesta ordem de chaves:
{{"justificativa": "<uma frase citando o trecho que decidiu a nota>", "nota": <número>}}"""

PEDIDO = """Critério de acerto deste caso:
{criterio}

Resposta a avaliar:
{resposta}"""


@dataclass(frozen=True)
class Veredito:
    nota: float | None
    justificativa: str


def _extrair_json(texto: str) -> dict[str, object] | None:
    """O juiz às vezes embrulha o JSON em texto; pega o primeiro objeto."""
    achado = re.search(r"\{.*\}", texto, re.DOTALL)
    if achado is None:
        return None

    try:
        analisado = json.loads(achado.group())
    except json.JSONDecodeError:
        return None

    return analisado if isinstance(analisado, dict) else None


def julgar(
    provedor: Provedor,
    modelo: str,
    rubrica: str,
    criterio: str,
    resposta: str,
) -> Veredito:
    try:
        saida = provedor.responder(
            modelo=modelo,
            sistema=INSTRUCAO.format(rubrica=rubrica),
            entrada=PEDIDO.format(criterio=criterio, resposta=resposta),
            esforco="low",
        )
    except FalhaDoProvedor as erro:
        return Veredito(nota=None, justificativa=f"o juiz falhou: {erro}")

    analisado = _extrair_json(saida.texto)
    if analisado is None:
        return Veredito(nota=None, justificativa="o juiz nao devolveu JSON")

    nota = analisado.get("nota")
    if not isinstance(nota, (int, float)):
        return Veredito(nota=None, justificativa="o juiz nao devolveu uma nota numerica")

    justificativa = analisado.get("justificativa")
    return Veredito(
        nota=float(nota),
        justificativa=justificativa if isinstance(justificativa, str) else "",
    )
