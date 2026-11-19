import pandas as pd

from riskradar_pipeline.renaest.recife import contar_chamados, comparar_recife


def test_contar_chamados_le_csv_cttu(tmp_path):
    (tmp_path / "acidentes-2022.csv").write_text(
        '"Protocolo";"data";"natureza"\n'
        '"1";"2022-01-01";"COM VÍTIMA"\n'
        '"2";"2022-01-02";"SEM VÍTIMA"\n'
        '"3";"";"SEM VÍTIMA"\n',
        encoding="utf-8",
    )
    result = contar_chamados(tmp_path)
    assert result.to_dict("records") == [{"ano": 2022, "recife_chamados": 2}]


def test_comparar_recife_calcula_diferenca():
    chamados = pd.DataFrame(
        {"ano": [2022, 2023], "recife_chamados": [110, 90]}
    )
    renaest = pd.DataFrame(
        {
            "ano": [2022, 2023, 2023],
            "codigo_ibge": ["2611606", "2611606", "2600054"],
        }
    )
    result = comparar_recife(chamados, renaest)
    assert result["renaest_recife"].tolist() == [1, 1]
    assert result["diferenca_pct"].tolist() == [10900.0, 8900.0]
    assert result["observacao"].str.contains("não têm").all()
