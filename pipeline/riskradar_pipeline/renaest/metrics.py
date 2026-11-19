"""Métricas de viabilidade do RENAEST por UF e ano.

Tudo é calculado a partir do DataFrame normalizado em ``preparar``. As funções
são puras (não leem disco) para serem testáveis e reproduzíveis.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from . import config

logger = logging.getLogger(__name__)

# Campos-chave cujo preenchimento medimos. A presença é verificada pelo nome
# final (após ``models`` mapear os nomes reais uma única vez).
KEY_FIELDS = [
    "data_sinistro",
    "codigo_ibge",
    "via_tipo",
    "tipo_sinistro",
    "fase_dia",
    "latitude",
    "longitude",
]


def _filled(series: pd.Series) -> pd.Series:
    if series.dtype.kind in "ifu":
        return series.notna()
    text = series.astype(str).str.strip()
    missing = text.eq("") | text.str.lower().isin({"nan", "none", "nat", "nao_informado"})
    return series.notna() & ~missing


def _pct(mask: pd.Series) -> float:
    return round(100.0 * float(mask.mean()), 2) if len(mask) else 0.0


def metricas_por_uf_ano(df: pd.DataFrame, key_fields: list[str] | None = None) -> pd.DataFrame:
    """Tabela com uma linha por (uf, ano) e as métricas da Fase 2."""
    key_fields = key_fields or KEY_FIELDS
    rows: list[dict] = []
    if df.empty:
        return pd.DataFrame()
    for (uf, ano), group in df.groupby(["uf", "ano"], sort=True):
        row = {
            "uf": uf,
            "ano": int(ano),
            "n_sinistros": int(len(group)),
            "n_com_obito": int(group.get("com_obito", pd.Series(False, index=group.index)).sum()),
            "pct_com_obito": _pct(group.get("com_obito", pd.Series(False, index=group.index))),
            "n_coord_numerica": int(group.get("coord_numerica", pd.Series(False, index=group.index)).sum()),
            "n_coord_valida": int(group.get("coord_valida", pd.Series(False, index=group.index)).sum()),
            "pct_coord_valida": _pct(group.get("coord_valida", pd.Series(False, index=group.index))),
            "n_coord_suspeita": int(
                (group.get("coord_valida", False) & group.get("coord_suspeita", False)).sum()
            ),
            "pct_coord_suspeita_entre_validas": round(
                100.0
                * float(
                    (group.get("coord_valida", False) & group.get("coord_suspeita", False)).sum()
                    / max(int(group.get("coord_valida", pd.Series(False, index=group.index)).sum()), 1)
                ),
                2,
            ),
            "n_coord_util": int(
                (group.get("coord_valida", False) & ~group.get("coord_suspeita", False)).sum()
            ),
            "pct_coord_util": _pct(
                group.get("coord_valida", False) & ~group.get("coord_suspeita", False)
            ),
            "n_municipios": int(group.get("codigo_ibge", pd.Series(dtype=str)).nunique()),
            "n_gravidade_utilizavel": int(
                group.get("gravidade_utilizavel", pd.Series(False, index=group.index)).sum()
            ),
            "pct_gravidade_utilizavel": _pct(
                group.get("gravidade_utilizavel", pd.Series(False, index=group.index))
            ),
        }
        for field in key_fields:
            if field in group.columns:
                row[f"pct_preenchido_{field}"] = _pct(_filled(group[field]))
            else:
                row[f"pct_preenchido_{field}"] = 0.0
        rows.append(row)
    result = pd.DataFrame(rows)
    return result.sort_values(["uf", "ano"]).reset_index(drop=True)


def distribuicao_categoria(
    df: pd.DataFrame, column: str, by: tuple[str, ...] = ("uf", "ano")
) -> pd.DataFrame:
    """Contagem e % de cada valor de uma coluna categórica, por UF/ano.

    Valores vazios são reportados como ``(nao_informado)`` para que a métrica
    de não preenchimento fique explícita.
    """
    if df.empty or column not in df.columns:
        return pd.DataFrame()
    work = df.copy()
    work[column] = work[column].astype(str).str.strip().replace({"nan": ""})
    work[column] = work[column].where(work[column].ne(""), "(nao_informado)")
    grouped = (
        work.groupby([*by, column], sort=True, dropna=False)
        .size()
        .rename("n")
        .reset_index()
    )
    totals = grouped.groupby(list(by))["n"].transform("sum")
    grouped["pct"] = (100.0 * grouped["n"] / totals).round(2)
    return grouped


def pct_nao_informado(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """% de não informado por UF/ano para uma coluna categórica."""
    if df.empty or column not in df.columns:
        return pd.DataFrame()
    work = df.copy()
    work["_missing"] = ~_filled(work[column])
    result = (
        work.groupby(["uf", "ano"], sort=True)["_missing"]
        .agg(n="size", n_nao_informado="sum")
        .reset_index()
    )
    result["pct_nao_informado"] = (100.0 * result["n_nao_informado"] / result["n"]).round(2)
    return result


def cobertura_municipal(df: pd.DataFrame) -> pd.DataFrame:
    """Volume por (UF, ano, município), com código IBGE."""
    if df.empty or "codigo_ibge" not in df.columns:
        return pd.DataFrame()
    work = df.copy()
    work["codigo_ibge"] = work["codigo_ibge"].astype(str).str.strip()
    result = (
        work.groupby(["uf", "ano", "codigo_ibge"], sort=True)
        .agg(
            municipio=("municipio", "first"),
            n_sinistros=("codigo_ibge", "size"),
            n_coord_util=("coord_util", "sum"),
        )
        .reset_index()
    )
    result["n_coord_util"] = result["n_coord_util"].astype(int)
    return result


def anos_com_queda_abrupta(
    resumo: pd.DataFrame,
    drop_pct: float = config.VIABILITY["drop_pct"],
    current_year: int = config.CURRENT_YEAR,
) -> pd.DataFrame:
    """Marca UF/ano cujo volume caiu abaixo de ``drop_pct`` da mediana anterior.

    Só compara com anos anteriores disponíveis (até 3). O primeiro ano de cada
    UF nunca é marcado. O ano corrente é parcial e, por isso, não é classificado
    como queda abrupta; a coluna ``parcial`` deixa isso explícito.
    """
    rows = []
    for uf, group in resumo.groupby("uf", sort=True):
        group = group.sort_values("ano")
        values = group["n_sinistros"].to_numpy(dtype=float)
        years = group["ano"].to_numpy(dtype=int)
        for index in range(1, len(group)):
            window = values[max(0, index - 3):index]
            median = float(np.median(window)) if len(window) else 0.0
            threshold = median * drop_pct
            partial = bool(int(years[index]) == current_year)
            rows.append(
                {
                    "uf": uf,
                    "ano": int(years[index]),
                    "n_sinistros": int(values[index]),
                    "mediana_3_anos_anteriores": round(median, 1),
                    "parcial": partial,
                    "queda_abrupta": bool(
                        not partial and median > 0 and values[index] < threshold
                    ),
                }
            )
    return pd.DataFrame(rows)


def resumo_por_uf(metricas: pd.DataFrame, current_year: int = config.CURRENT_YEAR) -> pd.DataFrame:
    """Consolida as métricas anuais em uma linha por UF."""
    if metricas.empty:
        return pd.DataFrame()
    complete = metricas[metricas["ano"] < current_year]
    rows = []
    for uf, group in metricas.groupby("uf", sort=True):
        group_complete = complete[complete["uf"] == uf].sort_values("ano")
        recent = group_complete.tail(config.RECENT_COMPLETE_YEARS)
        rows.append(
            {
                "uf": uf,
                "anos_disponiveis": int(group["ano"].nunique()),
                "anos_completos_recentes": int(len(recent)),
                "n_total": int(group["n_sinistros"].sum()),
                "n_total_completos": int(group_complete["n_sinistros"].sum()),
                "n_recentes": int(recent["n_sinistros"].sum()),
                "n_coord_util_recentes": int(recent["n_coord_util"].sum()),
                "pct_coord_util_recentes": round(
                    100.0 * recent["n_coord_util"].sum() / max(recent["n_sinistros"].sum(), 1), 2
                ),
                "pct_coord_valida_total": round(
                    100.0 * group["n_coord_valida"].sum() / max(group["n_sinistros"].sum(), 1), 2
                ),
                "pct_coord_suspeita_entre_validas": round(
                    100.0 * group["n_coord_suspeita"].sum() / max(group["n_coord_valida"].sum(), 1), 2
                ),
                "pct_com_obito": round(
                    100.0 * group["n_com_obito"].sum() / max(group["n_sinistros"].sum(), 1), 2
                ),
                "pct_gravidade_utilizavel": round(
                    100.0 * group["n_gravidade_utilizavel"].sum() / max(group["n_sinistros"].sum(), 1), 2
                ),
                "ano_ultimo": int(group["ano"].max()),
                "ano_atual_parcial": bool((group["ano"] == current_year).any()),
            }
        )
    return pd.DataFrame(rows)
