from __future__ import annotations

import pandas as pd

from riskradar_pipeline.renaest.metrics import (
    anos_com_queda_abrupta,
    cobertura_municipal,
    distribuicao_categoria,
    metricas_por_uf_ano,
    pct_nao_informado,
    resumo_por_uf,
)


def _frame():
    rows = []
    for index in range(10):
        rows.append(
            {
                "uf": "PE",
                "ano": 2023,
                "codigo_ibge": "2611606",
                "municipio": "Recife",
                "data_sinistro": "2023-01-01",
                "via_tipo": "Urbana" if index < 6 else "",
                "tipo_sinistro": "Colisão",
                "fase_dia": "Pleno dia",
                "latitude": -8.05 + index * 0.0001,
                "longitude": -34.9,
                "coord_numerica": True,
                "coord_valida": True,
                "coord_suspeita": index >= 8,
                "coord_util": index < 8,
                "com_obito": index == 0,
                "gravidade_utilizavel": True,
                "mortos": 1 if index == 0 else 0,
                "feridos_graves": 1,
                "feridos_leves": 0,
                "ilesos": 0,
            }
        )
    return pd.DataFrame(rows)


def test_metricas_por_uf_ano():
    result = metricas_por_uf_ano(_frame())
    assert len(result) == 1
    row = result.iloc[0]
    assert row["n_sinistros"] == 10
    assert row["n_com_obito"] == 1
    assert row["pct_coord_valida"] == 100.0
    assert row["n_coord_suspeita"] == 2
    assert row["pct_coord_util"] == 80.0
    assert row["pct_preenchido_via_tipo"] == 60.0
    assert row["pct_gravidade_utilizavel"] == 100.0


def test_distribuicao_categoria_reports_missing():
    result = distribuicao_categoria(_frame(), "via_tipo")
    values = dict(zip(result["via_tipo"], result["n"]))
    assert values["Urbana"] == 6
    assert values["(nao_informado)"] == 4


def test_pct_nao_informado():
    result = pct_nao_informado(_frame(), "via_tipo")
    assert result.iloc[0]["pct_nao_informado"] == 40.0


def test_pct_nao_informado_trata_rotulo_nao_informado():
    frame = _frame()
    frame.loc[frame.index[-4:], "via_tipo"] = "nao_informado"
    result = pct_nao_informado(frame, "via_tipo")
    assert result.iloc[0]["pct_nao_informado"] == 40.0


def test_cobertura_municipal():
    result = cobertura_municipal(_frame())
    assert result.iloc[0]["codigo_ibge"] == "2611606"
    assert result.iloc[0]["n_sinistros"] == 10
    assert result.iloc[0]["n_coord_util"] == 8


def test_queda_abrupta_flags_drop():
    resumo = pd.DataFrame(
        {
            "uf": ["PE"] * 4,
            "ano": [2021, 2022, 2023, 2024],
            "n_sinistros": [1000, 1100, 1200, 100],
        }
    )
    result = anos_com_queda_abrupta(resumo, drop_pct=0.35)
    flagged = result[result["queda_abrupta"]]
    assert flagged["ano"].tolist() == [2024]


def test_queda_abrupta_nao_marca_ano_corrente_parcial():
    resumo = pd.DataFrame(
        {
            "uf": ["PE"] * 4,
            "ano": [2021, 2022, 2023, 2026],
            "n_sinistros": [1000, 1100, 1200, 100],
        }
    )
    result = anos_com_queda_abrupta(resumo, drop_pct=0.35, current_year=2026)
    last = result[result["ano"] == 2026].iloc[0]
    assert bool(last["parcial"]) is True
    assert bool(last["queda_abrupta"]) is False


def test_resumo_por_uf_uses_recent_complete_years():
    frame = _frame()
    extra = frame.copy()
    extra["ano"] = 2026
    metricas = metricas_por_uf_ano(pd.concat([frame, extra]))
    result = resumo_por_uf(metricas, current_year=2026)
    row = result.iloc[0]
    assert bool(row["ano_atual_parcial"]) is True
    assert row["n_recentes"] == 10  # 2026 não entra no cálculo recente
    assert row["pct_coord_util_recentes"] == 80.0
