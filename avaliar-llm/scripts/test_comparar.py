"""Testes da parte que decide o veredito.

Um erro aqui não quebra nada visivelmente: ele produz uma conclusão errada com
cara de rigor. Por isso a estatística é testada contra casos cuja resposta se
conhece de antemão.

    python -m pytest scripts/test_comparar.py
"""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest
from comparar import achar_regressoes, diferenca_com_intervalo, ler_execucoes, percentil
from conjunto import ConjuntoInvalido, conferir_congelamento, congelar, ler_casos


def notas_com_ruido(quantidade: int, media: float, ruido: float, semente: int) -> dict[str, float]:
    sorteador = random.Random(semente)
    return {
        f"cx-{indice:03d}": media + sorteador.uniform(-ruido, ruido)
        for indice in range(quantidade)
    }


class TestDiferencaComIntervalo:
    def test_variantes_iguais_com_ruido_ficam_dentro_do_ruido(self) -> None:
        # Mesma qualidade real, ruído de medição. O intervalo tem que cruzar zero:
        # dizer "melhorou" aqui é o erro que a skill existe para impedir.
        base = notas_com_ruido(60, media=2.0, ruido=0.8, semente=1)
        candidata = notas_com_ruido(60, media=2.0, ruido=0.8, semente=2)

        diferenca = diferenca_com_intervalo(base, candidata, semente=7)

        assert diferenca.veredito == "dentro do ruido"
        assert diferenca.minimo < 0 < diferenca.maximo

    def test_melhora_grande_e_reconhecida(self) -> None:
        base = notas_com_ruido(60, media=1.0, ruido=0.3, semente=1)
        candidata = notas_com_ruido(60, media=2.5, ruido=0.3, semente=2)

        diferenca = diferenca_com_intervalo(base, candidata, semente=7)

        assert diferenca.veredito == "melhora sustentada"
        assert diferenca.minimo > 0

    def test_piora_grande_e_reconhecida(self) -> None:
        base = notas_com_ruido(60, media=2.5, ruido=0.3, semente=1)
        candidata = notas_com_ruido(60, media=1.0, ruido=0.3, semente=2)

        diferenca = diferenca_com_intervalo(base, candidata, semente=7)

        assert diferenca.veredito == "piora sustentada"
        assert diferenca.maximo < 0

    def test_conjunto_pequeno_alarga_o_intervalo(self) -> None:
        # A mesma melhora média medida em poucos casos não sustenta conclusão.
        # É por isso que o mínimo de 30 casos existe.
        pequeno = diferenca_com_intervalo(
            notas_com_ruido(6, media=2.0, ruido=1.0, semente=1),
            notas_com_ruido(6, media=2.3, ruido=1.0, semente=2),
            semente=7,
        )
        grande = diferenca_com_intervalo(
            notas_com_ruido(300, media=2.0, ruido=1.0, semente=1),
            notas_com_ruido(300, media=2.3, ruido=1.0, semente=2),
            semente=7,
        )

        assert (pequeno.maximo - pequeno.minimo) > (grande.maximo - grande.minimo)

    def test_mesma_semente_da_o_mesmo_intervalo(self) -> None:
        base = notas_com_ruido(40, media=2.0, ruido=0.5, semente=1)
        candidata = notas_com_ruido(40, media=2.2, ruido=0.5, semente=2)

        primeira = diferenca_com_intervalo(base, candidata, semente=99)
        segunda = diferenca_com_intervalo(base, candidata, semente=99)

        assert primeira == segunda

    def test_so_compara_casos_presentes_nas_duas(self) -> None:
        base = {"a": 1.0, "b": 2.0, "c": 3.0}
        candidata = {"b": 3.0, "c": 4.0, "d": 9.0}

        diferenca = diferenca_com_intervalo(base, candidata, semente=1)

        # Só b e c são comparáveis, e ambos subiram exatamente 1.
        assert diferenca.media == pytest.approx(1.0)


class TestRegressoes:
    def test_encontra_caso_que_piorou_mesmo_com_media_subindo(self) -> None:
        base = {"a": 1.0, "b": 3.0}
        candidata = {"a": 3.0, "b": 2.0}

        assert sum(candidata.values()) > sum(base.values())
        assert achar_regressoes(base, candidata) == ["b"]

    def test_sem_piora_nao_lista_nada(self) -> None:
        assert achar_regressoes({"a": 1.0}, {"a": 2.0}) == []


class TestPercentil:
    def test_lista_vazia_nao_estoura(self) -> None:
        assert percentil([], 0.95) == 0

    def test_p95_pega_a_cauda(self) -> None:
        valores = [10] * 95 + [900] * 5
        assert percentil(valores, 0.95) == 900


class TestCongelamento:
    def test_conjunto_alterado_e_recusado(self, tmp_path: Path) -> None:
        caminho = tmp_path / "conjunto.jsonl"
        caminho.write_text('{"id":"a","entrada":"x","criterio":"y"}\n', encoding="utf-8")
        congelar(caminho)

        conferir_congelamento(caminho)

        caminho.write_text('{"id":"a","entrada":"OUTRO","criterio":"y"}\n', encoding="utf-8")
        with pytest.raises(ConjuntoInvalido, match="mudou depois de congelado"):
            conferir_congelamento(caminho)

    def test_sem_congelar_e_recusado(self, tmp_path: Path) -> None:
        caminho = tmp_path / "conjunto.jsonl"
        caminho.write_text('{"id":"a","entrada":"x","criterio":"y"}\n', encoding="utf-8")

        with pytest.raises(ConjuntoInvalido, match="nao foi congelado"):
            conferir_congelamento(caminho)


class TestLeituraDoConjunto:
    def test_id_repetido_e_recusado(self, tmp_path: Path) -> None:
        caminho = tmp_path / "conjunto.jsonl"
        caminho.write_text(
            '{"id":"a","entrada":"x","criterio":"y"}\n{"id":"a","entrada":"z","criterio":"y"}\n',
            encoding="utf-8",
        )

        with pytest.raises(ConjuntoInvalido, match="id repetido"):
            ler_casos(caminho)

    def test_campo_faltando_e_recusado(self, tmp_path: Path) -> None:
        caminho = tmp_path / "conjunto.jsonl"
        caminho.write_text('{"id":"a","entrada":"x"}\n', encoding="utf-8")

        with pytest.raises(ConjuntoInvalido, match="criterio"):
            ler_casos(caminho)

    def test_conjunto_vazio_e_recusado(self, tmp_path: Path) -> None:
        caminho = tmp_path / "conjunto.jsonl"
        caminho.write_text("\n\n", encoding="utf-8")

        with pytest.raises(ConjuntoInvalido, match="vazio"):
            ler_casos(caminho)


class TestLeituraDeExecucoes:
    def test_media_por_caso_entre_repeticoes(self, tmp_path: Path) -> None:
        for repeticao, nota in enumerate([1.0, 3.0], start=1):
            registro = {
                "id": "cx-001",
                "resposta": "",
                "nota": nota,
                "justificativa": "",
                "tokens_entrada": 1,
                "tokens_saida": 1,
                "custo": 0.5,
                "latencia_ms": 10,
                "falhou": False,
            }
            (tmp_path / f"v-{repeticao}.jsonl").write_text(
                json.dumps(registro) + "\n", encoding="utf-8"
            )

        execucao = ler_execucoes(tmp_path, "v")

        assert execucao.notas == {"cx-001": 2.0}
        assert execucao.custo_total == pytest.approx(1.0)

    def test_caso_sem_nota_nao_vira_zero(self, tmp_path: Path) -> None:
        # Falha de formato é categoria própria. Contar como zero misturaria
        # "respondeu mal" com "nao deu para avaliar".
        registro = {
            "id": "cx-001",
            "resposta": "",
            "nota": None,
            "justificativa": "o juiz nao devolveu JSON",
            "tokens_entrada": 1,
            "tokens_saida": 1,
            "custo": 0.0,
            "latencia_ms": 10,
            "falhou": False,
        }
        (tmp_path / "v-1.jsonl").write_text(json.dumps(registro) + "\n", encoding="utf-8")

        execucao = ler_execucoes(tmp_path, "v")

        assert execucao.notas == {}
        assert execucao.sem_nota == 1

    def test_variante_sem_execucao_avisa(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError, match="nenhuma execucao"):
            ler_execucoes(tmp_path, "inexistente")
