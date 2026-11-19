from __future__ import annotations

import pandas as pd

from riskradar_pipeline.renaest.prepare import (
    convert_accidents_chunk,
    convert_victims_chunk,
    derive_via_tipo,
)


def test_derive_via_tipo_distinguishes_urban_and_state():
    road = pd.Series(["MUNICIPAL", "MUNICIPAL", "ESTADUAL", "FEDERAL", "NAO INFORMADO"])
    address = pd.Series(["RUA DAS FLORES", "RODOVIA BR-101", "PE-15", "BR-101", ""])
    result = derive_via_tipo(road, address)
    assert result.tolist() == ["urbana", "municipal", "estadual", "federal", "nao_informado"]


def test_convert_accidents_filters_northeast_and_derives_fields():
    frame = pd.DataFrame(
        [
            {
                "num_acidente": "1",
                "chv_localidade": "PE123",
                "data_acidente": "2024-01-02",
                "uf_acidente": "PE",
                "ano_acidente": "2024",
                "mes_acidente": "01",
                "codigo_ibge": "2611606",
                "fase_dia": "TARDE",
                "tp_acidente": "COLISAO",
                "cond_meteorologica": "CLARO",
                "end_acidente": "AV BOA VIAGEM",
                "km_via_acidente": "0000",
                "latitude_acidente": "-8.0512345",
                "longitude_acidente": "-34.9012345",
                "tp_rodovia": "MUNICIPAL",
                "cond_pista": "SECA",
                "tp_pista": "SIMPLES  SEM CICLOVIA",
                "qtde_envolvidos": "2",
                "qtde_feridosilesos": "1",
                "qtde_obitos": "0",
                "qtde_acid_com_obitos": "0",
            },
            {
                "num_acidente": "2",
                "chv_localidade": "SP123",
                "data_acidente": "2024-01-02",
                "uf_acidente": "SP",
                "ano_acidente": "2024",
                "mes_acidente": "01",
                "codigo_ibge": "3550308",
                "fase_dia": "NOITE",
                "tp_acidente": "COLISAO",
                "cond_meteorologica": "CLARO",
                "end_acidente": "AV PAULISTA",
                "km_via_acidente": "10",
                "latitude_acidente": "-23.5",
                "longitude_acidente": "-46.6",
                "tp_rodovia": "MUNICIPAL",
                "cond_pista": "SECA",
                "tp_pista": "SIMPLES  SEM CICLOVIA",
                "qtde_envolvidos": "2",
                "qtde_feridosilesos": "0",
                "qtde_obitos": "0",
                "qtde_acid_com_obitos": "0",
            },
        ]
    )
    result = convert_accidents_chunk(frame)
    assert len(result) == 1
    row = result.iloc[0]
    assert row["uf"] == "PE"
    assert row["via_tipo"] == "urbana"
    assert row["latitude"] == -8.0512345
    assert row["km_via"] == 0
    assert str(row["data_sinistro"].date()) == "2024-01-02"


def test_convert_accidents_handles_comma_decimal():
    frame = pd.DataFrame(
        {
            "num_acidente": ["1"],
            "uf_acidente": ["BA"],
            "ano_acidente": ["2023"],
            "latitude_acidente": ["-12,9715"],
            "longitude_acidente": ["-38,5012"],
        }
    )
    result = convert_accidents_chunk(frame)
    assert abs(result.iloc[0]["latitude"] - -12.9715) < 1e-6
    assert abs(result.iloc[0]["longitude"] - -38.5012) < 1e-6


def test_convert_victims_filters_and_types():
    frame = pd.DataFrame(
        [
            {
                "num_acidente": "10",
                "uf_acidente": "CE",
                "ano_acidente": "2024",
                "gravidade_lesao": "GRAVE",
                "qtde_envolvidos": "1",
                "qtde_feridosilesos": "1",
                "qtde_obitos": "0",
            },
            {
                "num_acidente": "11",
                "uf_acidente": "SP",
                "ano_acidente": "2024",
                "gravidade_lesao": "FATAL",
                "qtde_envolvidos": "1",
                "qtde_feridosilesos": "0",
                "qtde_obitos": "1",
            },
        ]
    )
    result = convert_victims_chunk(frame)
    assert len(result) == 1
    assert result.iloc[0]["gravidade_lesao"] == "GRAVE"
    assert result.iloc[0]["qtde_obitos"] == 0
