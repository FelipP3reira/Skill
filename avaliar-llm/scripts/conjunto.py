"""Leitura, validação e congelamento do conjunto de avaliação.

O congelamento existe por um motivo só: comparar a variante A medida no conjunto
v1 com a variante B medida no v2 não compara nada. O hash torna essa troca
impossível de passar despercebida.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

CAMPOS_OBRIGATORIOS = ("id", "entrada", "criterio")
MINIMO_DE_CASOS = 30


@dataclass(frozen=True)
class Caso:
    id: str
    entrada: str
    criterio: str
    origem: str


class ConjuntoInvalido(Exception):
    """O conjunto não pode ser usado para medir."""


def ler_casos(caminho: Path) -> list[Caso]:
    """Lê o JSONL e recusa qualquer coisa que invalidaria a medição."""
    if not caminho.exists():
        raise ConjuntoInvalido(f"nao encontrei {caminho}")

    casos: list[Caso] = []
    vistos: set[str] = set()

    for numero, linha in enumerate(caminho.read_text(encoding="utf-8").splitlines(), start=1):
        if linha.strip() == "":
            continue

        try:
            bruto = json.loads(linha)
        except json.JSONDecodeError as erro:
            raise ConjuntoInvalido(f"linha {numero} nao e JSON valido: {erro.msg}") from erro

        faltando = [campo for campo in CAMPOS_OBRIGATORIOS if not bruto.get(campo)]
        if faltando:
            raise ConjuntoInvalido(f"linha {numero} sem {', '.join(faltando)}")

        if bruto["id"] in vistos:
            raise ConjuntoInvalido(f"linha {numero}: id repetido '{bruto['id']}'")
        vistos.add(bruto["id"])

        casos.append(
            Caso(
                id=bruto["id"],
                entrada=bruto["entrada"],
                criterio=bruto["criterio"],
                origem=bruto.get("origem", "nao informada"),
            )
        )

    if not casos:
        raise ConjuntoInvalido("o conjunto esta vazio")

    return casos


def impressao_digital(caminho: Path) -> str:
    """Hash do arquivo cru. Qualquer edição muda o valor."""
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def congelar(caminho: Path) -> str:
    digital = impressao_digital(caminho)
    caminho.with_suffix(".lock").write_text(digital + "\n", encoding="utf-8")
    return digital


def conferir_congelamento(caminho: Path) -> None:
    """Aborta se o conjunto mudou depois de congelado."""
    trava = caminho.with_suffix(".lock")

    if not trava.exists():
        raise ConjuntoInvalido(
            f"o conjunto nao foi congelado. Rode: python scripts/montar_conjunto.py {caminho}"
        )

    esperado = trava.read_text(encoding="utf-8").strip()
    atual = impressao_digital(caminho)

    if esperado != atual:
        raise ConjuntoInvalido(
            "o conjunto mudou depois de congelado. Comparar execucoes feitas em conjuntos "
            "diferentes nao compara nada. Congele de novo e refaca TODAS as variantes."
        )
