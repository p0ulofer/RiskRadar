"""Validação cruzada limitada com os chamados de trânsito do Recife.

A base pública da CTTU (``dados.recife.pe.gov.br``) tem CSVs de chamados de
sinistros de 2015 a 2024. Os arquivos de 2018 em diante **não trazem
coordenadas**, apenas endereço textual, então não é possível comparar hotspots
espaciais. O que dá para comparar é o volume anual de registros do município do
Recife (código IBGE 2611606) com a série do RENAEST.

As definições não são idênticas: a CTTU publica *chamados* e o RENAEST publica
*sinistros* estatísticos; a própria CTTU alerta que os totais podem divergir dos
relatórios anuais. Por isso o resultado é descritivo, não um teste de acurácia.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pandas as pd

from . import config

logger = logging.getLogger(__name__)

RECIFE_IBGE = "2611606"
RECIFE_NOTE = (
    "Comparação apenas de volume: os CSVs da CTTU de 2018–2024 não têm "
    "coordenadas e usam a definição de 'chamados', distinta de 'sinistros'."
)
_FILENAME = re.compile(r"acidentes[-_](\d{4})\.csv$", re.IGNORECASE)


def contar_chamados(recife_dir: str | Path) -> pd.DataFrame:
    """Conta linhas por ano nos CSVs ``acidentes-AAAA.csv`` da CTTU."""
    base = Path(recife_dir)
    rows = []
    for path in sorted(base.glob("acidentes-*.csv")):
        match = _FILENAME.search(path.name)
        if not match:
            continue
        year = int(match.group(1))
        frame = pd.read_csv(
            path,
            sep=";",
            encoding="utf-8-sig",
            dtype=str,
            keep_default_na=False,
            na_values=[],
            engine="python",
        )
        # Linhas sem data ou com data inválida não são sinistros contáveis.
        if "data" in frame.columns:
            dates = pd.to_datetime(frame["data"], errors="coerce", format="mixed")
            count = int(dates.notna().sum())
        else:
            count = int(len(frame))
        rows.append({"ano": year, "recife_chamados": count})
    return pd.DataFrame(rows).sort_values("ano").reset_index(drop=True)


def comparar_recife(
    chamados: pd.DataFrame,
    renaest: pd.DataFrame,
    codigo_ibge: str = RECIFE_IBGE,
) -> pd.DataFrame:
    """Compara a contagem anual da CTTU com os sinistros do RENAEST no Recife."""
    if renaest.empty:
        return pd.DataFrame()
    work = renaest.loc[renaest["codigo_ibge"].astype(str).eq(str(codigo_ibge))]
    if work.empty:
        return pd.DataFrame()
    renaest_counts = (
        work.groupby("ano", sort=True)
        .size()
        .rename("renaest_recife")
        .reset_index()
    )
    merged = renaest_counts.merge(chamados, on="ano", how="inner")
    if merged.empty:
        return merged
    merged["diferenca_abs"] = merged["recife_chamados"] - merged["renaest_recife"]
    merged["diferenca_pct"] = (
        100.0 * merged["diferenca_abs"] / merged["renaest_recife"].replace(0, pd.NA)
    ).round(2)
    merged["observacao"] = RECIFE_NOTE
    return merged.reset_index(drop=True)


def validar_recife(
    recife_dir: str | Path,
    renaest: pd.DataFrame | None = None,
    out_path: Path = config.METRICS_DIR / "recife_validacao.csv",
) -> pd.DataFrame:
    """Gera ``recife_validacao.csv`` a partir dos CSVs baixados da CTTU."""
    if renaest is None:
        from .analysis import carregar_preparado

        renaest = carregar_preparado("PE")
    chamados = contar_chamados(recife_dir)
    result = comparar_recife(chamados, renaest)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(out_path, index=False)
    logger.info("Validação Recife gravada em %s (%d anos)", out_path, len(result))
    return result
