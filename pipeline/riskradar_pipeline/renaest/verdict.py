"""Veredito de viabilidade por UF, com critérios explícitos e configuráveis."""

from __future__ import annotations

import logging

import pandas as pd

from . import config

logger = logging.getLogger(__name__)


def _recent_complete(metricas: pd.DataFrame, uf: str, current_year: int) -> pd.DataFrame:
    group = metricas[(metricas["uf"] == uf) & (metricas["ano"] < current_year)]
    return group.sort_values("ano").tail(config.RECENT_COMPLETE_YEARS)


def classificar_uf(
    metricas: pd.DataFrame,
    current_year: int = config.CURRENT_YEAR,
    thresholds: dict | None = None,
) -> pd.DataFrame:
    """Classifica cada UF em ``viavel``, ``parcial`` ou ``inviavel``.

    Critérios (todos configuráveis em ``config.VIABILITY``):

    1. ``anos``: pelo menos ``min_recent_years`` anos completos recentes com
       volume >= ``min_records_per_year``;
    2. ``coordenadas``: >= ``min_valid_coord_pct`` de coordenadas válidas e não
       suspeitas nos anos recentes;
    3. ``volume``: >= ``min_valid_records`` registros válidos nos anos recentes.

    ``viavel`` = 3/3; ``parcial`` = 2/3 (metade arredondada para cima);
    ``inviavel`` = 0–1/3. A justificativa numérica acompanha cada linha.
    """
    limits = {**config.VIABILITY, **(thresholds or {})}
    rows = []
    for uf in config.NORTHEAST_UFS:
        recent = _recent_complete(metricas, uf, current_year)
        years_with_data = recent[recent["n_sinistros"] >= limits["min_records_per_year"]]
        n_years = int(len(years_with_data))
        n_total = int(recent["n_sinistros"].sum())
        n_valid = int(recent["n_coord_util"].sum())
        pct_valid = round(100.0 * n_valid / max(n_total, 1), 2)

        years_ok = n_years >= int(limits["min_recent_years"])
        coord_ok = pct_valid >= 100.0 * float(limits["min_valid_coord_pct"])
        volume_ok = n_valid >= int(limits["min_valid_records"])
        met = int(years_ok) + int(coord_ok) + int(volume_ok)

        if met == 3:
            verdict = "viavel"
        elif met == 2:
            verdict = "parcial"
        else:
            verdict = "inviavel"

        pct_valid_text = f"{pct_valid:.2f}".replace(".", ",")
        n_valid_text = f"{n_valid:,}".replace(",", ".")
        details = []
        details.append(
            f"{n_years} ano(s) completo(s) recente(s) com envio"
            f" (critério: >= {limits['min_recent_years']})"
        )
        details.append(
            f"{pct_valid_text}% de coordenadas válidas e não suspeitas"
            f" (critério: >= {100 * limits['min_valid_coord_pct']:.0f}%)"
        )
        details.append(
            f"{n_valid_text} registros válidos nos anos recentes"
            f" (critério: >= {limits['min_valid_records']})"
        )
        rows.append(
            {
                "uf": uf,
                "veredito": verdict,
                "criterios_atendidos": f"{met}/3",
                "anos_recentes_com_envio": n_years,
                "anos_recentes_avaliados": ",".join(str(int(y)) for y in recent["ano"]),
                "n_registros_recentes": n_total,
                "n_coord_util_recentes": n_valid,
                "pct_coord_util_recentes": pct_valid,
                "criterio_anos": years_ok,
                "criterio_coordenadas": coord_ok,
                "criterio_volume": volume_ok,
                "quality_flag": "parcial" if verdict == "parcial" else ("ok" if verdict == "viavel" else "inviavel"),
                "justificativa": "; ".join(details),
            }
        )
    result = pd.DataFrame(rows)
    logger.info("Veredito: %s", result.set_index("uf")["veredito"].to_dict())
    return result


def ufs_utilizaveis(vereditos: pd.DataFrame) -> list[str]:
    """UFs viáveis ou parciais, na ordem do recorte."""
    allowed = set(vereditos.loc[vereditos["veredito"].isin(["viavel", "parcial"]), "uf"])
    return [uf for uf in config.NORTHEAST_UFS if uf in allowed]
