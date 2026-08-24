"""Acesso ao modelo, atrás de uma interface.

A implementação falsa existe para que o processo inteiro possa ser exercitado sem
rede e sem gastar — inclusive no teste. Trocar o provedor não muda nenhum outro
arquivo.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Protocol

# Tabela de preços em dólar por milhão de tokens, copiada da documentação em
# 2026-06. Preço muda; por isso fica visível aqui e não escondido numa conta.
PRECOS_POR_MILHAO: dict[str, tuple[float, float]] = {
    "claude-opus-5": (5.00, 25.00),
    "claude-sonnet-5": (3.00, 15.00),
    "claude-haiku-4-5": (1.00, 5.00),
}


@dataclass(frozen=True)
class Resposta:
    texto: str
    tokens_entrada: int
    tokens_saida: int
    latencia_ms: int

    def custo_em_dolares(self, modelo: str) -> float:
        entrada, saida = PRECOS_POR_MILHAO.get(modelo, (0.0, 0.0))
        return (self.tokens_entrada * entrada + self.tokens_saida * saida) / 1_000_000


class FalhaDoProvedor(Exception):
    """Erro que impede obter a resposta de um caso."""


class Provedor(Protocol):
    def responder(self, modelo: str, sistema: str, entrada: str, esforco: str) -> Resposta: ...


class ProvedorAnthropic:
    """Chama a API de verdade. Requer credencial no ambiente."""

    def __init__(self, max_tokens: int = 4096) -> None:
        import anthropic

        self._anthropic = anthropic
        self._cliente = anthropic.Anthropic()
        self._max_tokens = max_tokens

    def responder(self, modelo: str, sistema: str, entrada: str, esforco: str) -> Resposta:
        comeco = time.perf_counter()

        try:
            resposta = self._cliente.messages.create(
                model=modelo,
                max_tokens=self._max_tokens,
                system=sistema,
                messages=[{"role": "user", "content": entrada}],
                thinking={"type": "adaptive"},
                output_config={"effort": esforco},
            )
        except self._anthropic.RateLimitError as erro:
            raise FalhaDoProvedor(f"limite de chamadas atingido: {erro}") from erro
        except self._anthropic.APIStatusError as erro:
            raise FalhaDoProvedor(f"a API recusou ({erro.status_code}): {erro}") from erro
        except self._anthropic.APIConnectionError as erro:
            raise FalhaDoProvedor(f"nao consegui alcancar a API: {erro}") from erro

        # Uma recusa vem com HTTP 200; sem checar isso ela viraria "resposta vazia"
        # e entraria no placar como nota baixa em vez de recusa.
        if resposta.stop_reason == "refusal":
            raise FalhaDoProvedor("o modelo recusou responder este caso")

        texto = "".join(bloco.text for bloco in resposta.content if bloco.type == "text")

        return Resposta(
            texto=texto,
            tokens_entrada=resposta.usage.input_tokens,
            tokens_saida=resposta.usage.output_tokens,
            latencia_ms=int((time.perf_counter() - comeco) * 1000),
        )


class ProvedorFalso:
    """Devolve respostas preparadas, na ordem em que os casos chegam.

    Serve para exercitar o processo sem rede: montar conjunto, rodar, comparar e
    ler o relatório, tudo de graça.
    """

    def __init__(self, respostas: dict[str, str], latencia_ms: int = 5) -> None:
        self._respostas = respostas
        self._latencia_ms = latencia_ms
        self.chamadas: list[str] = []

    def responder(self, modelo: str, sistema: str, entrada: str, esforco: str) -> Resposta:
        self.chamadas.append(entrada)
        texto = self._respostas.get(entrada, "")

        if texto == "":
            raise FalhaDoProvedor(f"o provedor falso nao tem resposta para: {entrada[:40]}")

        return Resposta(
            texto=texto,
            tokens_entrada=len(sistema.split()) + len(entrada.split()),
            tokens_saida=len(texto.split()),
            latencia_ms=self._latencia_ms,
        )
