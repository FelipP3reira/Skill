"""Roda uma variante sobre o conjunto congelado (passo 4 da skill).

    python scripts/rodar_avaliacao.py --variante atual --repeticoes 3

As saídas cruas vão para `avaliacao/execucoes/<variante>-<n>.jsonl` e não devem
ser editadas: são a prova de onde o placar veio.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from conjunto import Caso, ConjuntoInvalido, conferir_congelamento, ler_casos
from juiz import julgar
from provedor import (
    FalhaDoProvedor,
    PerfilDeEnsaio,
    Provedor,
    ProvedorAnthropic,
    ProvedorDeEnsaio,
)

# Juiz diferente do avaliado por padrao: um modelo tende a preferir a propria
# saida, e usar o mesmo dos dois lados mede essa preferencia junto com a
# qualidade. Sai mais barato de quebra.
MODELO_DO_JUIZ_PADRAO = "claude-haiku-4-5"


@dataclass(frozen=True)
class Variante:
    nome: str
    modelo: str
    sistema: str
    esforco: str
    ensaio: PerfilDeEnsaio | None


@dataclass(frozen=True)
class Resultado:
    id: str
    resposta: str
    nota: float | None
    justificativa: str
    tokens_entrada: int
    tokens_saida: int
    custo: float
    latencia_ms: int
    falhou: bool


def carregar_variante(caminho: Path, nome: str) -> Variante:
    if not caminho.exists():
        raise ConjuntoInvalido(f"nao encontrei {caminho}")

    definicoes = json.loads(caminho.read_text(encoding="utf-8"))
    if nome not in definicoes:
        disponiveis = ", ".join(sorted(definicoes)) or "nenhuma"
        raise ConjuntoInvalido(f"variante '{nome}' nao existe. Disponiveis: {disponiveis}")

    bruto = definicoes[nome]
    ensaio = bruto.get("ensaio")

    return Variante(
        nome=nome,
        modelo=bruto.get("modelo", "claude-opus-5"),
        sistema=bruto["sistema"],
        esforco=bruto.get("esforco", "high"),
        ensaio=PerfilDeEnsaio(**ensaio) if ensaio else None,
    )


def exigir_metricas_escolhidas(pasta: Path) -> None:
    """O passo 3 é um portão, não uma sugestão.

    Escolher a métrica depois de ver o resultado é escolher o teste depois de ver
    o dado, então rodar sem tê-las declarado fica bloqueado aqui.
    """
    if not (pasta / "metricas.md").exists():
        raise ConjuntoInvalido(
            "escreva avaliacao/metricas.md antes de rodar (passo 3): quais metricas "
            "e por que cada uma. Consulte REFERENCE.md."
        )


def avaliar_caso(
    provedor: Provedor,
    variante: Variante,
    rubrica: str,
    caso: Caso,
    modelo_do_juiz: str,
) -> Resultado:
    try:
        saida = provedor.responder(
            modelo=variante.modelo,
            sistema=variante.sistema,
            entrada=caso.entrada,
            esforco=variante.esforco,
        )
    except FalhaDoProvedor as erro:
        return Resultado(
            id=caso.id,
            resposta="",
            nota=None,
            justificativa=str(erro),
            tokens_entrada=0,
            tokens_saida=0,
            custo=0.0,
            latencia_ms=0,
            falhou=True,
        )

    veredito = julgar(provedor, modelo_do_juiz, rubrica, caso.criterio, saida.texto)

    return Resultado(
        id=caso.id,
        resposta=saida.texto,
        nota=veredito.nota,
        justificativa=veredito.justificativa,
        tokens_entrada=saida.tokens_entrada,
        tokens_saida=saida.tokens_saida,
        custo=saida.custo_em_dolares(variante.modelo),
        latencia_ms=saida.latencia_ms,
        falhou=False,
    )


def gravar(destino: Path, resultados: list[Resultado]) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    linhas = (json.dumps(asdict(resultado), ensure_ascii=False) for resultado in resultados)
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def montar_provedor(variante: Variante, repeticao: int) -> Provedor:
    """Ensaio quando a variante declara um perfil; API de verdade caso contrário."""
    if variante.ensaio is None:
        return ProvedorAnthropic()

    # Semente por variante e repetição: o ensaio é reproduzível, mas cada
    # repetição varia — que é justamente o que o passo 5 precisa enxergar.
    semente = hash((variante.nome, repeticao)) % 10_000
    return ProvedorDeEnsaio(variante.ensaio, semente=semente)


def main() -> int:
    analisador = argparse.ArgumentParser(description=__doc__)
    analisador.add_argument("--variante", required=True)
    analisador.add_argument("--repeticoes", type=int, default=3)
    analisador.add_argument("--pasta", type=Path, default=Path("avaliacao"))
    analisador.add_argument(
        "--modelo-do-juiz",
        default=MODELO_DO_JUIZ_PADRAO,
        help=f"modelo que aplica a rubrica (padrao: {MODELO_DO_JUIZ_PADRAO})",
    )
    argumentos = analisador.parse_args()

    if argumentos.repeticoes < 3:
        print(
            "Menos de 3 repeticoes nao mostra a variancia do proprio modelo, e sem ela\n"
            "o passo 5 nao tem contra o que comparar.",
            file=sys.stderr,
        )
        return 1

    conjunto = argumentos.pasta / "conjunto.jsonl"

    try:
        exigir_metricas_escolhidas(argumentos.pasta)
        conferir_congelamento(conjunto)
        casos = ler_casos(conjunto)
        variante = carregar_variante(argumentos.pasta / "variantes.json", argumentos.variante)
    except ConjuntoInvalido as erro:
        print(f"Nao posso rodar: {erro}", file=sys.stderr)
        return 1

    if argumentos.modelo_do_juiz == variante.modelo:
        print(
            f"Aviso: o juiz e a variante usam o mesmo modelo ({variante.modelo}).\n"
            "Um modelo tende a preferir a propria saida, entao parte do que voce vai\n"
            "medir e essa preferencia. Prefira um juiz de familia diferente.",
            file=sys.stderr,
        )

    rubrica = (argumentos.pasta / "rubrica.md").read_text(encoding="utf-8")

    if variante.ensaio is not None:
        print(
            f"ENSAIO SIMULADO — as notas de '{variante.nome}' sao sorteadas do perfil\n"
            "declarado em variantes.json. Nenhum modelo foi chamado. Nao use para\n"
            "concluir nada sobre um sistema real.",
            file=sys.stderr,
        )

    for repeticao in range(1, argumentos.repeticoes + 1):
        provedor = montar_provedor(variante, repeticao)
        resultados = [
            avaliar_caso(provedor, variante, rubrica, caso, argumentos.modelo_do_juiz)
            for caso in casos
        ]
        destino = argumentos.pasta / "execucoes" / f"{variante.nome}-{repeticao}.jsonl"
        gravar(destino, resultados)

        falhas = sum(1 for resultado in resultados if resultado.falhou)
        sem_nota = sum(1 for resultado in resultados if resultado.nota is None)
        custo = sum(resultado.custo for resultado in resultados)
        print(
            f"{destino.name}: {len(resultados)} casos, {falhas} falhas, "
            f"{sem_nota} sem nota, US$ {custo:.4f}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
