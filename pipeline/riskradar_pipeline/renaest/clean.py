"""Limpeza e controle de qualidade dos registros do RENAEST.

As funções são parametrizadas pelos nomes reais de coluna, porque o RENAEST já
mudou o cabeçalho entre publicações. A semântica (qual coluna é latitude etc.)
é resolvida em ``models.py`` depois da inspeção; aqui ficam apenas as regras.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from collections import Counter

import numpy as np
import pandas as pd

from . import config

logger = logging.getLogger(__name__)


def strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(text))
    return normalized.encode("ascii", "ignore").decode("ascii")


# Os tokens de ausência são comparados em caixa alta e sem acento.
_MISSING_UPPER = {strip_accents(token).upper() for token in config.MISSING_TOKENS} | {""}


def clean_text(series: pd.Series) -> pd.Series:
    """Espaços normalizados; ``nan`` textual vira string vazia."""
    text = series.astype(str).str.strip()
    # A maioria dos arquivos já vem com um único espaço entre palavras; o
    # replace por regex só é aplicado se houver espaço duplo (economia grande
    # em 33 milhões de linhas).
    if bool(text.str.contains("  ", regex=False, na=False).any()):
        text = text.str.replace(r"\s+", " ", regex=True)
    return text.replace({"nan": "", "None": "", "NA": "", "<NA>": ""})


def is_missing_text(series: pd.Series) -> pd.Series:
    """Marca textos que representam ausência de informação."""
    text = series.astype(str).str.strip()
    has_accents = bool(text.str.contains(r"[^\x00-\x7F]", regex=True, na=False).any())
    if has_accents:
        normalized = text.map(lambda value: strip_accents(value).upper())
    else:
        normalized = text.str.upper()
    return normalized.isin(_MISSING_UPPER)


def normalize_categorical(series: pd.Series) -> pd.Series:
    """Texto em caixa alta; valores de ausência viram string vazia."""
    text = series.astype(str).str.strip()
    has_accents = bool(text.str.contains(r"[^\x00-\x7F]", regex=True, na=False).any())
    upper = text.map(lambda value: strip_accents(value).upper()) if has_accents else text.str.upper()
    return upper.where(~upper.isin(_MISSING_UPPER), "")


def parse_number(series: pd.Series) -> pd.Series:
    """Converte texto numérico brasileiro (vírgula decimal) para float.

    Aceita ``-8,0512``, ``10``, ``1.234,5`` e rejeita texto não numérico.
    """
    text = series.astype(str).str.strip()
    if bool(text.str.contains(",", regex=False, na=False).any()):
        has_comma = text.str.contains(",", regex=False, na=False)
        has_dot = text.str.contains(r"\.", regex=True, na=False)
        both = has_comma & has_dot
        text = text.where(~both, text.str.replace(".", "", regex=False))
        text = text.str.replace(",", ".", regex=False)
    return pd.to_numeric(text, errors="coerce")


def coordenada_valida(
    lat: pd.Series,
    lng: pd.Series,
    uf: pd.Series,
    brazil: dict = config.BRAZIL_BOUNDS,
    uf_bounds: dict = config.UF_BOUNDS,
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Classifica coordenadas em (numérica, dentro do Brasil, dentro da UF).

    ``lat``/``lng`` devem ser numéricos (use ``parse_number`` antes).
    """
    numeric = lat.notna() & lng.notna()
    not_zero = ~((lat == 0) & (lng == 0))
    in_brazil = (
        lat.between(brazil["lat_min"], brazil["lat_max"])
        & lng.between(brazil["lng_min"], brazil["lng_max"])
        & not_zero
    )
    in_uf = pd.Series(False, index=lat.index)
    for uf_code, bounds in uf_bounds.items():
        mask = uf.astype(str).str.upper().eq(uf_code)
        if not mask.any():
            continue
        in_uf.loc[mask] = (
            lat.loc[mask].between(bounds["lat_min"], bounds["lat_max"])
            & lng.loc[mask].between(bounds["lng_min"], bounds["lng_max"])
        )
    # UF fora do recorte: aceita o retângulo do Brasil (não penaliza).
    known = uf.astype(str).str.upper().isin(set(uf_bounds))
    in_uf = in_uf.where(known, in_brazil)
    return numeric, in_brazil, in_uf & in_brazil


def _coord_key(lat: pd.Series, lng: pd.Series) -> pd.Series:
    """Par de coordenadas arredondado a 5 casas (~1 m), como texto."""
    lat_num = pd.to_numeric(lat, errors="coerce")
    lng_num = pd.to_numeric(lng, errors="coerce")
    return (
        lat_num.round(config.COORD_DECIMALS).astype("string")
        + ","
        + lng_num.round(config.COORD_DECIMALS).astype("string")
    )


def marcar_coordenadas_suspeitas(
    df: pd.DataFrame,
    lat_col: str = "latitude",
    lng_col: str = "longitude",
    group_col: str | None = "codigo_ibge",
    min_repeats: int = config.SUSPICIOUS_MIN_REPEATS,
    dominance_pct: float = config.SUSPICIOUS_DOMINANCE_PCT,
) -> pd.DataFrame:
    """Marca coordenadas suspeitas de centroide municipal / valor padrão.

    Dois critérios independentes:

    1. o mesmo par (lat, lng) aparece ``min_repeats`` vezes ou mais em todo o
       conjunto (ex.: centroide do município repetido em todos os registros);
    2. dentro do grupo (município, quando disponível), o par mais frequente
       domina mais de ``dominance_pct`` dos registros.

    Devolve uma cópia com ``coord_suspeita`` (bool) e ``coord_suspeita_motivo``.
    """
    work = df.copy()
    valid = work[lat_col].notna() & work[lng_col].notna()
    keys = _coord_key(work[lat_col], work[lng_col])
    work["coord_par"] = keys

    global_counts = keys[valid].value_counts()
    repeated = set(global_counts[global_counts >= min_repeats].index)

    motive = pd.Series("", index=work.index, dtype=object)
    motive.loc[valid & keys.isin(repeated)] = "par_repetido"

    if group_col and group_col in work.columns:
        group_keys = work[group_col].astype("string").fillna("")
        # Evita grupo enorme e vazio (município não informado) virar suspeito.
        non_empty = valid & group_keys.ne("")
        if non_empty.any():
            grouped = (
                work.loc[non_empty]
                .assign(_grupo=group_keys[non_empty])
                .groupby(["_grupo", "coord_par"], sort=False)
                .size()
                .rename("n")
                .reset_index()
            )
            totals = grouped.groupby("_grupo")["n"].transform("sum")
            grouped["pct"] = grouped["n"] / totals
            dominant = grouped[grouped["pct"] > dominance_pct]
            dominant_pairs = set(zip(dominant["_grupo"], dominant["coord_par"]))
            pair_index = list(zip(group_keys[non_empty], keys[non_empty]))
            dominance_mask = pd.Series(
                [pair in dominant_pairs for pair in pair_index],
                index=work.index[non_empty],
            )
            motive.loc[dominance_mask & motive.eq("")] = "dominante_no_municipio"

    work["coord_suspeita"] = motive.ne("")
    work["coord_suspeita_motivo"] = motive
    return work


def classificar_gravidade(
    df: pd.DataFrame,
    obitos_col: str | None,
    feridos_cols: list[str],
    feridos_raw_cols: list[str] | None = None,
) -> pd.DataFrame:
    """Deriva ``mortos``/``feridos_graves``/``feridos_leves``/``ilesos``.

    O RENAEST guarda vítimas na tabela ``Vitimas``; esta função agrega os
    valores já somados por sinistro. Se a agregação não existir, tenta as
    colunas brutas de contagem de vítimas.
    """
    work = df.copy()
    work["mortos"] = (
        parse_number(work[obitos_col]).fillna(0).round().astype(int)
        if obitos_col and obitos_col in work.columns
        else pd.Series(0, index=work.index, dtype=int)
    )
    for target, candidates in (
        ("feridos_graves", feridos_cols),
        ("feridos_leves", feridos_raw_cols or []),
    ):
        column = next((name for name in candidates if name in work.columns), None)
        work[target] = (
            parse_number(work[column]).fillna(0).round().astype(int)
            if column
            else pd.Series(0, index=work.index, dtype=int)
        )
    if "ilesos" not in work.columns:
        work["ilesos"] = 0
    work["ilesos"] = parse_number(work["ilesos"]).fillna(0).round().astype(int)
    work["feridos"] = work["feridos_graves"] + work["feridos_leves"]
    work["com_obito"] = work["mortos"] > 0
    return work


def score_severidade(row: pd.Series | dict) -> int:
    """Pesos 1/4/13 — idênticos aos da PRF, aplicados só ao RENAEST."""
    mortos = int(row.get("mortos", 0) or 0)
    feridos = int(row.get("feridos_graves", 0) or 0) + int(
        row.get("feridos_leves", 0) or 0
    )
    if mortos > 0:
        return int(config.SEVERITY_WEIGHTS["mortos"])
    if feridos > 0:
        return int(config.SEVERITY_WEIGHTS["feridos"])
    return int(config.SEVERITY_WEIGHTS["sem_vitimas"])


def add_score(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    work["pontos"] = [score_severidade(row) for row in work.to_dict("records")]
    return work


def deduplicar(df: pd.DataFrame, subset: list[str]) -> tuple[pd.DataFrame, int]:
    """Remove duplicatas pela chave informada e devolve (df, nº removido)."""
    before = len(df)
    work = df.drop_duplicates(subset=subset, keep="first").reset_index(drop=True)
    return work, before - len(work)


def limpeza_stats(entrada: int, saida: int, motivos: Counter) -> dict:
    return {
        "entrada": int(entrada),
        "saida": int(saida),
        "descartes": {str(key): int(value) for key, value in motivos.items()},
        "total_descartado": int(entrada - saida),
    }
