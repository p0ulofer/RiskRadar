from __future__ import annotations

import zipfile
from pathlib import Path

import pandas as pd
import pytest

from riskradar_pipeline.renaest.load import (
    add_year,
    detect_delimiter,
    find_zip,
    normalize_column,
    normalize_columns,
    read_table,
    table_key,
)


def test_normalize_column_removes_accents_and_spaces():
    assert normalize_column("Código IBGE") == "codigo_ibge"
    assert normalize_column("  Data do Sinistro ") == "data_do_sinistro"
    assert normalize_column("tp_rodovia") == "tp_rodovia"


def test_normalize_columns_suffixes_duplicates():
    df = pd.DataFrame([[1, 2]], columns=["Latitude", "latitude"])
    result = normalize_columns(df)
    assert list(result.columns) == ["latitude", "latitude_1"]


def test_detect_delimiter_prefers_semicolon_header():
    assert detect_delimiter("id;nome;valor\n1;2;3") == ";"
    assert detect_delimiter("id,nome,valor\n1,2,3") == ","


def test_table_key_maps_members():
    assert table_key("Sinistros.csv") == "sinistros"
    assert table_key("diretorio/Vitimas.csv") == "vitimas"
    assert table_key("TipoVeiculo.csv") == "tipoveiculo"
    assert table_key("leia-me.txt") is None


def test_find_zip_picks_latest_name(tmp_path: Path):
    (tmp_path / "renaest_dabertos_20260112.zip").write_bytes(b"x")
    latest = tmp_path / "renaest_dabertos_20260912.zip"
    latest.write_bytes(b"x")
    assert find_zip(tmp_path) == latest


def test_read_table_detects_encoding_and_separator(tmp_path: Path):
    path = tmp_path / "sample.zip"
    content = "Código;Nome;Valor\n1;São Paulo;1,5\n"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("Localidade.csv", content.encode("latin-1"))
    df = read_table(path, "Localidade.csv")
    assert list(df.columns) == ["codigo", "nome", "valor"]
    assert df.iloc[0]["nome"] == "São Paulo"


def test_add_year_uses_date_column():
    df = pd.DataFrame({"data_sinistro": ["2024-01-02", "2025-12-31"]})
    result = add_year(df)
    assert result["ano"].tolist() == [2024, 2025]


def test_add_year_accepts_brazilian_dates():
    df = pd.DataFrame({"data_do_sinistro": ["02/01/2024", "31/12/2025"]})
    result = add_year(df)
    assert result["ano"].tolist() == [2024, 2025]


def test_add_year_fails_without_parseable_date():
    with pytest.raises(ValueError):
        add_year(pd.DataFrame({"foo": ["bar"]}))
