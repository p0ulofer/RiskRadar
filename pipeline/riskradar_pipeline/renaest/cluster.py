"""Clusterização de sinistros do RENAEST com DBSCAN (haversine).

Diferente da PRF (onde o trecho é uma rodovia federal), aqui cada grupo é um
par ``(UF, município)``: vias urbanas e estaduais de municípios diferentes não
devem se fundir. O DBSCAN é executado separadamente para cada grupo e cada
combinação de ``eps``/``min_samples``.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN

from . import config

logger = logging.getLogger(__name__)


def haversine_m(
    lat1: np.ndarray | float,
    lng1: np.ndarray | float,
    lat2: np.ndarray | float,
    lng2: np.ndarray | float,
) -> np.ndarray:
    """Distância haversine em metros entre pontos (graus decimais)."""
    lat1r = np.radians(lat1)
    lng1r = np.radians(lng1)
    lat2r = np.radians(lat2)
    lng2r = np.radians(lng2)
    dlat = lat2r - lat1r
    dlng = lng2r - lng1r
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1r) * np.cos(lat2r) * np.sin(dlng / 2.0) ** 2
    return 2.0 * config.EARTH_RADIUS_M * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def _coords_radians(df: pd.DataFrame) -> np.ndarray:
    return np.radians(df[["latitude", "longitude"]].to_numpy(dtype=float))


def _mode(values: pd.Series) -> str:
    values = values.dropna().astype(str).str.strip()
    values = values[values != ""]
    if values.empty:
        return ""
    return str(values.value_counts().idxmax())


def _top_counts(values: pd.Series, limit: int = config.TOP_ITEMS) -> list[dict]:
    values = values.dropna().astype(str).str.strip()
    values = values[values != ""]
    if values.empty:
        return []
    counts = values.value_counts().head(limit)
    return [{"nome": str(name), "n": int(count)} for name, count in counts.items()]


def _counts_by(values: pd.Series) -> dict:
    values = values.dropna().astype(str).str.strip()
    values = values[values != ""]
    counts = values.value_counts()
    return {str(key): int(count) for key, count in sorted(counts.items())}


def _radius_m(lats: np.ndarray, lngs: np.ndarray) -> int:
    center_lat = float(lats.mean())
    center_lng = float(lngs.mean())
    distances = haversine_m(center_lat, center_lng, lats, lngs)
    radius = float(np.percentile(distances, config.RADIUS_PERCENTILE))
    return int(round(np.clip(radius, config.RADIUS_MIN_M, config.RADIUS_MAX_M)))


def _record(
    group: pd.DataFrame,
    mask: np.ndarray,
    eps_m: int,
    min_samples: int,
    via_col: str | None,
    tipo_col: str | None,
) -> dict:
    subset = group.loc[mask]
    lats = subset["latitude"].to_numpy(dtype=float)
    lngs = subset["longitude"].to_numpy(dtype=float)
    record = {
        "uf": str(subset["uf"].iloc[0]),
        "codigo_ibge": str(subset["codigo_ibge"].iloc[0]),
        "municipio": _mode(subset["municipio"]),
        "lat": float(lats.mean()),
        "lng": float(lngs.mean()),
        "radius_m": _radius_m(lats, lngs),
        "n_acidentes": int(len(subset)),
        "mortos": int(subset["mortos"].sum()),
        "feridos_graves": int(subset["feridos_graves"].sum()),
        "feridos_leves": int(subset["feridos_leves"].sum()),
        "ilesos": int(subset["ilesos"].sum()),
        "score": int(subset["pontos"].sum()),
        "top_causas": _top_counts(subset["tipo_sinistro"]) if tipo_col else [],
        "top_tipos": _top_counts(subset["tipo_sinistro"]) if tipo_col else [],
        "fase_dia": _counts_by(subset["fase_dia"]) if "fase_dia" in subset else {},
        "por_ano": _counts_by(subset["ano"].astype(int).astype(str)),
        "eps_m": int(eps_m),
        "min_samples": int(min_samples),
    }
    if via_col and via_col in subset.columns:
        record["via_tipo"] = _mode(subset[via_col])
    return record


def cluster_group(
    group: pd.DataFrame,
    eps_m: int,
    min_samples: int,
    via_col: str | None = "via_tipo",
    tipo_col: str | None = "tipo_sinistro",
) -> tuple[pd.DataFrame, float]:
    """DBSCAN de um único grupo; devolve hotspots e % de pontos cobertos."""
    if len(group) < min_samples:
        return pd.DataFrame(), 0.0
    coords = _coords_radians(group)
    model = DBSCAN(
        eps=eps_m / config.EARTH_RADIUS_M,
        min_samples=min_samples,
        metric="haversine",
        algorithm="ball_tree",
    )
    labels = model.fit_predict(coords)
    records = []
    for label in sorted(set(labels)):
        if label == -1:
            continue
        mask = labels == label
        if mask.sum() < min_samples:
            continue
        records.append(_record(group, mask, eps_m, min_samples, via_col, tipo_col))
    covered = float((labels != -1).mean()) if len(labels) else 0.0
    return pd.DataFrame.from_records(records), covered


def cluster_by_params(
    df: pd.DataFrame,
    eps_m: int,
    min_samples: int,
    group_cols: tuple[str, ...] = ("uf", "codigo_ibge"),
    via_col: str | None = "via_tipo",
    tipo_col: str | None = "tipo_sinistro",
) -> tuple[pd.DataFrame, dict]:
    """Executa o DBSCAN por grupo e devolve hotspots + resumo de cobertura."""
    if df.empty:
        return pd.DataFrame(), {"n_hotspots": 0, "pct_dentro": 0.0, "n_grupos": 0}
    records = []
    covered_total = 0
    for _, group in df.groupby(list(group_cols), sort=True):
        hotspots, covered = cluster_group(
            group, eps_m, min_samples, via_col=via_col, tipo_col=tipo_col
        )
        if not hotspots.empty:
            records.append(hotspots)
        covered_total += covered * len(group)
    result = (
        pd.concat(records, ignore_index=True) if records else pd.DataFrame()
    )
    summary = {
        "n_hotspots": int(len(result)),
        "pct_dentro": float(covered_total / len(df)) if len(df) else 0.0,
        "n_grupos": int(df.groupby(list(group_cols)).ngroups),
    }
    return result, summary


def compare_params(
    df: pd.DataFrame,
    eps_options: list[int] | None = None,
    min_samples_options: list[int] | None = None,
) -> tuple[pd.DataFrame, dict[tuple[int, int], pd.DataFrame]]:
    """Compara todas as combinações e devolve tabela-resumo + hotspots por par."""
    eps_options = eps_options or config.DBSCAN_EPS_OPTIONS_M
    min_samples_options = min_samples_options or config.DBSCAN_MIN_SAMPLES_OPTIONS
    rows = []
    hotspots_by_param: dict[tuple[int, int], pd.DataFrame] = {}
    for eps_m in eps_options:
        for min_samples in min_samples_options:
            hotspots, summary = cluster_by_params(df, eps_m, min_samples)
            hotspots_by_param[(eps_m, min_samples)] = hotspots
            for uf, group in (
                hotspots.groupby("uf") if not hotspots.empty else []
            ):
                rows.append(
                    {
                        "eps_m": eps_m,
                        "min_samples": min_samples,
                        "uf": uf,
                        "n_hotspots": int(len(group)),
                        "sinistros_em_hotspots": int(group["n_acidentes"].sum()),
                    }
                )
            rows.append(
                {
                    "eps_m": eps_m,
                    "min_samples": min_samples,
                    "uf": "TOTAL",
                    "n_hotspots": summary["n_hotspots"],
                    "sinistros_em_hotspots": int(
                        hotspots["n_acidentes"].sum() if not hotspots.empty else 0
                    ),
                    "pct_dentro": round(summary["pct_dentro"] * 100, 2),
                }
            )
    return pd.DataFrame(rows), hotspots_by_param


def match_hotspots(
    current: pd.DataFrame,
    previous: pd.DataFrame,
    radius_m: float = config.STABILITY_MATCH_RADIUS_M,
) -> dict:
    """Estabilidade: fração dos hotspots do ano que reaparece no ano anterior.

    Um hotspot é "estável" se existe um hotspot do ano anterior a até
    ``radius_m`` do seu centro **no mesmo município**.
    """
    if current.empty or previous.empty:
        return {
            "n_atual": int(len(current)),
            "n_anterior": int(len(previous)),
            "n_casados": 0,
            "pct_estavel": 0.0,
        }
    matched = 0
    for uf, group in current.groupby("uf"):
        previous_uf = previous[previous["uf"] == uf]
        if previous_uf.empty:
            continue
        for municipio, group_mun in group.groupby("codigo_ibge"):
            previous_mun = previous_uf[previous_uf["codigo_ibge"] == municipio]
            if previous_mun.empty:
                continue
            distances = haversine_m(
                group_mun["lat"].to_numpy(dtype=float)[:, None],
                group_mun["lng"].to_numpy(dtype=float)[:, None],
                previous_mun["lat"].to_numpy(dtype=float)[None, :],
                previous_mun["lng"].to_numpy(dtype=float)[None, :],
            )
            matched += int((distances.min(axis=1) <= radius_m).sum())
    return {
        "n_atual": int(len(current)),
        "n_anterior": int(len(previous)),
        "n_casados": matched,
        "pct_estavel": round(100.0 * matched / len(current), 2),
    }


def stability_by_year(hotspots: pd.DataFrame) -> pd.DataFrame:
    """Estabilidade ano a ano, por UF, usando hotspots rotulados por ano."""
    rows = []
    years = sorted(hotspots["ano"].dropna().astype(int).unique())
    for uf, group in hotspots.groupby("uf"):
        for previous_year, current_year in zip(years, years[1:]):
            current = group[group["ano"] == current_year]
            previous = group[group["ano"] == previous_year]
            stats = match_hotspots(current, previous)
            rows.append({"uf": uf, "ano_anterior": previous_year, "ano": current_year, **stats})
    return pd.DataFrame(rows)
