from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
import pytest

from riskradar_pipeline.renaest.export import (
    assign_ids,
    build_document,
    validate_document,
)


def _hotspots():
    return pd.DataFrame(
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
                "top_tipos": [{"nome": "COLISAO", "n": 5}],
                "fase_dia": {"TARDE": 10},
                "por_ano": {"2024": 10},
                "quality_flag": "ok",
            },
            {
                "uf": "PE",
                "codigo_ibge": "2611606",
                "municipio": "RECIFE",
                "lat": -8.06,
                "lng": -34.91,
                "radius_m": 150,
                "via_tipo": "estadual",
                "n_acidentes": 5,
                "mortos": 0,
                "feridos_graves": 1,
                "feridos_leves": 0,
                "ilesos": 0,
                "score": 4,
                "level": "baixo",
                "top_tipos": [],
                "fase_dia": {},
                "por_ano": {"2024": 5},
                "quality_flag": "parcial",
            },
        ]
    )


def _vereditos():
    return pd.DataFrame(
        [
            {
                "uf": "PE",
                "veredito": "viavel",
                "pct_coord_valida_total": 80.0,
                "pct_coord_util_recentes": 70.0,
                "pct_coord_suspeita_entre_validas": 10.0,
                "anos_recentes_avaliados": "2023,2024,2025",
            }
        ]
    )


def test_assign_ids_are_stable_and_grouped():
    result = assign_ids(_hotspots())
    assert result.loc[result["score"] == 20, "id"].iloc[0] == "PE-2611606-0001"
    assert result.loc[result["score"] == 4, "id"].iloc[0] == "PE-2611606-0002"


def test_build_document_validates_and_has_renaest_meta():
    document = build_document(
        _hotspots(),
        _vereditos(),
        cuts={"medio": 4.0, "alto": 10.0, "critico": 20.0},
        ufs=["PE"],
        years=[2024],
        total_accidents=15,
        arquivo_origem="renaest_dabertos_20260912.zip",
        generated_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    validate_document(document)
    assert document["meta"]["fonte"] == "renaest"
    assert document["meta"]["quality_por_uf"]["PE"]["veredito"] == "viavel"
    assert document["meta"]["total_hotspots"] == 2
    assert document["hotspots"][0]["codigo_ibge"] == "2611606"


def test_invalid_hotspot_fails_validation():
    document = build_document(
        _hotspots(),
        _vereditos(),
        cuts={"medio": 4.0, "alto": 10.0, "critico": 20.0},
        ufs=["PE"],
        years=[2024],
        total_accidents=15,
        arquivo_origem="x.zip",
    )
    document["hotspots"][0]["lat"] = 99.0
    with pytest.raises(ValueError):
        validate_document(document)
