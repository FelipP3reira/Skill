"""Valida e congela o conjunto de avaliação (passo 2 da skill).

    python scripts/montar_conjunto.py avaliacao/conjunto.jsonl
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from conjunto import MINIMO_DE_CASOS, Caso, ConjuntoInvalido, congelar, ler_casos


def resumir_origens(casos: list[Caso]) -> str:
    contagem = Counter(caso.origem for caso in casos)
    return ", ".join(f"{origem}: {quantas}" for origem, quantas in contagem.most_common())


def main() -> int:
    analisador = argparse.ArgumentParser(description=__doc__)
    analisador.add_argument("caminho", type=Path, help="arquivo .jsonl do conjunto")
    argumentos = analisador.parse_args()

    try:
        casos = ler_casos(argumentos.caminho)
    except ConjuntoInvalido as erro:
        print(f"Conjunto recusado: {erro}", file=sys.stderr)
        return 1

    digital = congelar(argumentos.caminho)

    print(f"{len(casos)} casos validados.")
    print(f"Origens — {resumir_origens(casos)}")
    print(f"Congelado em {argumentos.caminho.with_suffix('.lock').name}: {digital[:16]}...")

    # Avisa em vez de recusar: conjunto pequeno ainda serve para indicar direção,
    # desde que o relatório diga que o resultado não é conclusivo.
    if len(casos) < MINIMO_DE_CASOS:
        print(
            f"\nAviso: {len(casos)} casos e menos que o minimo de {MINIMO_DE_CASOS}.\n"
            "A comparacao vai rodar, mas o intervalo de confianca sera largo demais\n"
            "para sustentar conclusao. Escreva isso no relatorio.",
            file=sys.stderr,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
