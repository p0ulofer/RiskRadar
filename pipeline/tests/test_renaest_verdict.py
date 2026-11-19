from __future__ import annotations

import pandas as pd

from riskradar_pipeline.renaest.verdict import classificar_uf, ufs_utilizaveis


def _metricas(uf: str, anos: list[int], n: int, n_valid: int) -> list[dict]:
    return [
        {
            "uf": uf,
            "ano": ano,
            "n_sinistros": n,
            "n_coord_util": n_valid,
            "n_coord_valida": n_valid,
            "n_coord_suspeita": 0,
            "n_com_obito": 0,
            "n_gravidade_utilizavel": n,
        }
        for ano in anos
    ]


def _frame(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows)


def test_viavel_requires_three_criteria():
    rows = _metricas("PE", [2023, 2024, 2025], 4000, 2000)
    result = classificar_uf(_frame(rows), current_year=2026)
    row = result.set_index("uf").loc["PE"]
    assert row["veredito"] == "viavel"
    assert row["criterios_atendidos"] == "3/3"
    assert row["pct_coord_util_recentes"] == 50.0


def test_parcial_with_two_criteria():
    # Volume alto e 3 anos, mas só 10% de coordenadas úteis.
    rows = _metricas("PE", [2023, 2024, 2025], 40000, 4000)
    result = classificar_uf(_frame(rows), current_year=2026)
    row = result.set_index("uf").loc["PE"]
    assert row["veredito"] == "parcial"
    assert row["criterios_atendidos"] == "2/3"


def test_inviavel_with_one_criterion():
    rows = _metricas("PE", [2023, 2024, 2025], 4000, 100)
    result = classificar_uf(_frame(rows), current_year=2026)
    row = result.set_index("uf").loc["PE"]
    assert row["veredito"] == "inviavel"
    assert row["criterios_atendidos"] == "1/3"


def test_missing_uf_is_inviavel():
    result = classificar_uf(_frame(_metricas("PE", [2023, 2024, 2025], 4000, 2000)), current_year=2026)
    row = result.set_index("uf").loc["MA"]
    assert row["veredito"] == "inviavel"
    assert row["criterios_atendidos"] == "0/3"


def test_current_year_is_excluded():
    rows = _metricas("PE", [2022, 2023, 2024], 4000, 2000)
    rows += _metricas("PE", [2026], 100, 10)
    result = classificar_uf(_frame(rows), current_year=2026)
    row = result.set_index("uf").loc["PE"]
    # 2022–2024 entram; 2026 (parcial) não.
    assert row["anos_recentes_avaliados"] == "2022,2023,2024"


def test_custom_thresholds_are_used():
    rows = _metricas("PE", [2023, 2024, 2025], 4000, 2000)
    result = classificar_uf(
        _frame(rows),
        current_year=2026,
        thresholds={"min_valid_coord_pct": 0.9},
    )
    assert result.set_index("uf").loc["PE", "veredito"] == "parcial"


def test_ufs_utilizaveis_filters():
    vereditos = pd.DataFrame(
        {
            "uf": ["MA", "PI", "CE", "RN"],
            "veredito": ["viavel", "parcial", "inviavel", "inviavel"],
        }
    )
    assert ufs_utilizaveis(vereditos) == ["MA", "PI"]
