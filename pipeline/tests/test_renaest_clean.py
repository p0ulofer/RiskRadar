from __future__ import annotations

import pandas as pd

from riskradar_pipeline.renaest.clean import (
    add_score,
    clean_text,
    coordenada_valida,
    marcar_coordenadas_suspeitas,
    normalize_categorical,
    parse_number,
    score_severidade,
)


def test_parse_number_brazilian_decimal():
    series = pd.Series(["1,5", "-8,0512", "10", "", "abc", "1.234,5"])
    parsed = parse_number(series)
    assert parsed.iloc[0] == 1.5
    assert parsed.iloc[1] == -8.0512
    assert parsed.iloc[2] == 10
    assert pd.isna(parsed.iloc[3])
    assert pd.isna(parsed.iloc[4])
    assert parsed.iloc[5] == 1234.5


def test_normalize_categorical_marks_missing():
    series = pd.Series(["Urbana", "Não informado", "IGNORADO", ""])
    result = normalize_categorical(series)
    assert result.iloc[0] == "URBANA"
    assert result.iloc[1] == ""
    assert result.iloc[2] == ""
    assert result.iloc[3] == ""


def test_clean_text_collapses_spaces():
    assert clean_text(pd.Series(["  a   b "])).iloc[0] == "a b"


def test_coordenada_valida_checks_brazil_and_uf():
    lat = pd.Series([-8.05, -8.05, 48.8, 0.0, -23.5])
    lng = pd.Series([-34.9, -46.0, 2.3, 0.0, -46.6])
    uf = pd.Series(["PE", "PE", "PE", "PE", "SP"])
    numeric, in_brazil, in_uf = coordenada_valida(lat, lng, uf)
    assert numeric.tolist() == [True, True, True, True, True]
    assert in_brazil.tolist() == [True, True, False, False, True]
    # -8,05/-46,0 é Brasil mas não Pernambuco; SP não está no recorte e cai no
    # retângulo do Brasil.
    assert in_uf.tolist() == [True, False, False, False, True]


def test_coordenada_valida_rejects_non_numeric():
    lat = pd.Series([float("nan")])
    lng = pd.Series([-34.9])
    uf = pd.Series(["PE"])
    numeric, in_brazil, in_uf = coordenada_valida(lat, lng, uf)
    assert not numeric.iloc[0]
    assert not in_brazil.iloc[0]
    assert not in_uf.iloc[0]


def test_suspicious_repeated_pair_is_flagged():
    # 25 sinistros no mesmo centroide + 3 pontos distintos.
    frame = pd.DataFrame(
        {
            "latitude": [-8.0] * 25 + [-8.1, -8.2, -8.3],
            "longitude": [-34.9] * 25 + [-34.91, -34.92, -34.93],
            "codigo_ibge": ["2611606"] * 28,
        }
    )
    result = marcar_coordenadas_suspeitas(frame, min_repeats=20, dominance_pct=0.99)
    assert int(result["coord_suspeita"].sum()) == 25
    assert (
        result.loc[result["coord_par"] == "-8.0,-34.9", "coord_suspeita_motivo"]
        == "par_repetido"
    ).all()


def test_suspicious_dominant_pair_within_municipality_is_flagged():
    frame = pd.DataFrame(
        {
            "latitude": ([0.0] * 5) + [-8.1, -8.2, -8.3, -8.4],
            "longitude": ([0.0] * 5) + [-34.91, -34.92, -34.93, -34.94],
            "codigo_ibge": ["2611606"] * 9,
        }
    )
    result = marcar_coordenadas_suspeitas(frame, min_repeats=20, dominance_pct=0.5)
    assert int(result["coord_suspeita"].sum()) == 5


def test_missing_coordinates_are_not_suspicious():
    frame = pd.DataFrame(
        {"latitude": [None, None], "longitude": [None, None], "codigo_ibge": ["1", "1"]}
    )
    result = marcar_coordenadas_suspeitas(frame)
    assert not result["coord_suspeita"].any()


def test_score_weights_follow_prf():
    assert score_severidade({"mortos": 1, "feridos_graves": 0, "feridos_leves": 0}) == 13
    assert score_severidade({"mortos": 0, "feridos_graves": 0, "feridos_leves": 1}) == 4
    assert score_severidade({"mortos": 0, "feridos_graves": 0, "feridos_leves": 0}) == 1


def test_add_score_uses_columns():
    frame = pd.DataFrame(
        {
            "mortos": [0, 1],
            "feridos_graves": [0, 0],
            "feridos_leves": [1, 0],
        }
    )
    assert add_score(frame)["pontos"].tolist() == [4, 13]
