from __future__ import annotations

import pandas as pd

from riskradar_pipeline.renaest.analysis import (
    _cluster_input,
    gerar_camada,
    relacao_vitimas,
)


def _prepared():
    return pd.DataFrame(
        {
            "uf": ["PE", "PE", "PE", "PE"],
            "ano": [2024, 2024, 2024, 2024],
            "codigo_ibge": ["2611606", "2611606", "2611606", "999"],
            "municipio": ["RECIFE", "RECIFE", "RECIFE", ""],
            "via_tipo": ["urbana", "estadual", "federal", "urbana"],
            "coord_util": [True, True, True, True],
            "num_acidente": [1, 2, 3, 4],
            "qtde_obitos": [1, 0, 0, 0],
            "qtde_feridosilesos": [0, 1, 0, 0],
            "tem_vinculo_vitimas": [True, False, True, False],
            "vit_linhas": [1, 0, 1, 0],
            "vit_obitos": [1, 0, 0, 0],
            "vit_feridos_ilesos": [0, 0, 0, 0],
        }
    )


def test_cluster_input_excludes_federal_and_invalid_municipality():
    result = _cluster_input(_prepared())
    assert len(result) == 2
    assert set(result["via_tipo"]) == {"urbana", "estadual"}


def test_relacao_vitimas_counts_both_sides():
    result = relacao_vitimas(_prepared().rename(columns={"uf_acidente": "uf"}))
    assert result["n_sinistros"] == 4
    assert result["soma_obitos_sinistros"] == 1
    assert result["soma_obitos_vitimas"] == 1
    assert result["n_sinistros_sem_vitimas"] == 2


def test_gerar_camada_marks_partial_and_validates(tmp_path):
    hotspots = pd.DataFrame(
        [
            {
                "uf": "PE",
                "codigo_ibge": "2611606",
                "municipio": "RECIFE",
                "lat": -8.05,
                "lng": -34.90,
                "radius_m": 200,
                "via_tipo": "urbana",
                "n_acidentes": 10,
                "mortos": 1,
                "feridos_graves": 2,
                "feridos_leves": 3,
                "ilesos": 0,
                "score": 20,
                "level": "alto",
                "top_tipos": [],
                "fase_dia": {"TARDE": 10},
                "por_ano": {"2024": 10},
                "quality_flag": "ok",
            },
            {
                "uf": "MA",
                "codigo_ibge": "2111300",
                "municipio": "SAO LUIS",
                "lat": -2.53,
                "lng": -44.30,
                "radius_m": 200,
                "via_tipo": "urbana",
                "n_acidentes": 5,
                "mortos": 0,
                "feridos_graves": 0,
                "feridos_leves": 1,
                "ilesos": 0,
                "score": 4,
                "level": "baixo",
                "top_tipos": [],
                "fase_dia": {},
                "por_ano": {"2024": 5},
                "quality_flag": "ok",
            },
        ]
    )
    vereditos = pd.DataFrame(
        [
            {
                "uf": "PE",
                "veredito": "viavel",
                "pct_coord_valida_total": 80.0,
                "pct_coord_util_recentes": 70.0,
                "pct_coord_suspeita_entre_validas": 10.0,
                "anos_recentes_avaliados": "2023,2024,2025",
            },
            {
                "uf": "MA",
                "veredito": "parcial",
                "pct_coord_valida_total": 40.0,
                "pct_coord_util_recentes": 30.0,
                "pct_coord_suspeita_entre_validas": 20.0,
                "anos_recentes_avaliados": "2023,2024,2025",
            },
        ]
    )
    out = tmp_path / "hotspots_renaest.json"
    result = gerar_camada(
        hotspots,
        vereditos,
        cuts={"medio": 4.0, "alto": 10.0, "critico": 20.0},
        total_accidents=15,
        arquivo_origem="x.zip",
        out_path=out,
    )
    document = result["document"]
    assert len(document["hotspots"]) == 2
    flags = {row["uf"]: row["quality_flag"] for row in document["hotspots"]}
    assert flags == {"PE": "ok", "MA": "parcial"}
    assert document["meta"]["fonte"] == "renaest"
