"""Compara duas variantes contra o ruído (passo 5 da skill).

    python scripts/comparar.py --base atual --candidata prompt-curto

Reamostra por bootstrap porque não assume distribuição nenhuma: só embaralha os
casos que você realmente mediu e pergunta quanto a diferença mudaria se o
conjunto fosse outro parecido.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

REAMOSTRAGENS = 5_000
CONFIANCA = 0.95


@dataclass(frozen=True)
class Execucao:
    variante: str
    notas: dict[str, float]
    custo_total: float
    latencias: list[int]
    sem_nota: int
    falhas: int


@dataclass(frozen=True)
class Diferenca:
    media: float
    minimo: float
    maximo: float

    @property
    def veredito(self) -> str:
        if self.minimo > 0:
            return "melhora sustentada"
        if self.maximo < 0:
            return "piora sustentada"
        return "dentro do ruido"


def ler_execucoes(pasta: Path, variante: str) -> Execucao:
    arquivos = sorted(pasta.glob(f"{variante}-*.jsonl"))
    if not arquivos:
        raise FileNotFoundError(f"nenhuma execucao de '{variante}' em {pasta}")

    # Média por caso entre as repetições: é o que separa a diferença entre
    # variantes da variação da variante consigo mesma.
    notas_por_caso: dict[str, list[float]] = {}
    custo = 0.0
    latencias: list[int] = []
    sem_nota = 0
    falhas = 0

    for arquivo in arquivos:
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            if linha.strip() == "":
                continue
            registro = json.loads(linha)

            custo += registro["custo"]
            falhas += 1 if registro["falhou"] else 0

            if registro["nota"] is None:
                sem_nota += 1
                continue

            notas_por_caso.setdefault(registro["id"], []).append(registro["nota"])
            latencias.append(registro["latencia_ms"])

    return Execucao(
        variante=variante,
        notas={caso: statistics.fmean(notas) for caso, notas in notas_por_caso.items()},
        custo_total=custo,
        latencias=latencias,
        sem_nota=sem_nota,
        falhas=falhas,
    )


def diferenca_com_intervalo(
    base: dict[str, float],
    candidata: dict[str, float],
    semente: int,
) -> Diferenca:
    """Bootstrap pareado: reamostra os CASOS, não as notas soltas.

    Parear importa porque caso difícil é difícil para as duas variantes; comparar
    médias soltas jogaria essa dificuldade dentro do ruído.
    """
    casos = sorted(set(base) & set(candidata))
    diferencas = [candidata[caso] - base[caso] for caso in casos]

    sorteador = random.Random(semente)
    medias: list[float] = []

    for _ in range(REAMOSTRAGENS):
        amostra = [sorteador.choice(diferencas) for _ in diferencas]
        medias.append(statistics.fmean(amostra))

    medias.sort()
    margem = (1 - CONFIANCA) / 2
    piso = medias[int(margem * REAMOSTRAGENS)]
    teto = medias[int((1 - margem) * REAMOSTRAGENS) - 1]

    return Diferenca(media=statistics.fmean(diferencas), minimo=piso, maximo=teto)


def achar_regressoes(base: dict[str, float], candidata: dict[str, float]) -> list[str]:
    """Casos que pioraram, mesmo que a média tenha subido."""
    return sorted(caso for caso in set(base) & set(candidata) if candidata[caso] < base[caso])


def percentil(valores: list[int], fracao: float) -> int:
    if not valores:
        return 0
    ordenados = sorted(valores)
    return ordenados[min(int(fracao * len(ordenados)), len(ordenados) - 1)]


def imprimir_relatorio(base: Execucao, candidata: Execucao, diferenca: Diferenca) -> None:
    print(f"\n{candidata.variante} contra {base.variante}\n" + "=" * 50)
    print(f"casos comparados: {len(set(base.notas) & set(candidata.notas))}")
    print(f"\nnota media  {base.variante}: {statistics.fmean(base.notas.values()):.3f}")
    print(f"nota media  {candidata.variante}: {statistics.fmean(candidata.notas.values()):.3f}")
    print(
        f"\ndiferenca: {diferenca.media:+.3f} "
        f"(intervalo {CONFIANCA:.0%}: {diferenca.minimo:+.3f} a {diferenca.maximo:+.3f})"
    )
    print(f"VEREDITO: {diferenca.veredito.upper()}")

    if diferenca.veredito == "dentro do ruido":
        print("\nA mudanca nao fez diferenca mensuravel com este conjunto.")
        print("Recomendacao padrao: fique com a variante mais barata.")

    regressoes = achar_regressoes(base.notas, candidata.notas)
    print(f"\nregressoes: {len(regressoes)}")
    for caso in regressoes[:10]:
        print(f"  {caso}: {base.notas[caso]:.2f} -> {candidata.notas[caso]:.2f}")
    if len(regressoes) > 10:
        print(f"  ... e mais {len(regressoes) - 10}")

    print("\ncusto e latencia")
    for execucao in (base, candidata):
        print(
            f"  {execucao.variante}: US$ {execucao.custo_total:.4f} | "
            f"p95 {percentil(execucao.latencias, 0.95)}ms | "
            f"{execucao.sem_nota} sem nota | {execucao.falhas} falhas"
        )


def main() -> int:
    analisador = argparse.ArgumentParser(description=__doc__)
    analisador.add_argument("--base", required=True)
    analisador.add_argument("--candidata", required=True)
    analisador.add_argument("--pasta", type=Path, default=Path("avaliacao/execucoes"))
    analisador.add_argument("--semente", type=int, default=1, help="fixa a reamostragem")
    argumentos = analisador.parse_args()

    try:
        base = ler_execucoes(argumentos.pasta, argumentos.base)
        candidata = ler_execucoes(argumentos.pasta, argumentos.candidata)
    except FileNotFoundError as erro:
        print(f"Nao posso comparar: {erro}", file=sys.stderr)
        return 1

    compartilhados = set(base.notas) & set(candidata.notas)
    if not compartilhados:
        print("As duas variantes nao tem nenhum caso com nota em comum.", file=sys.stderr)
        return 1

    diferenca = diferenca_com_intervalo(base.notas, candidata.notas, argumentos.semente)
    imprimir_relatorio(base, candidata, diferenca)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
