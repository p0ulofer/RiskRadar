from __future__ import annotations

import pandas as pd

from riskradar_pipeline.renaest.cluster import (
    cluster_by_params,
    cluster_group,
    haversine_m,
    match_hotspots,
)


def _group(center: tuple[float, float], count: int, uf: str = "PE", municipio: str = "Recife"):
    rows = []
    for index in range(count):
        rows.append(
            {
                "uf": uf,
                "codigo_ibge": municipio,
                "municipio": "Recife" if municipio == "2611606" else "Olinda",
                "latitude": center[0] + (index - count / 2) * 0.0002,
                "longitude": center[1] + (index - count / 2) * 0.0002,
                "ano": 2024,
                "pontos": 4,
                "mortos": 0,
                "feridos_graves": 1,
                "feridos_leves": 0,
                "ilesos": 0,
                "fase_dia": "Pleno dia",
                "tipo_sinistro": "Colisão",
                "via_tipo": "Urbana",
            }
        )
    return pd.DataFrame(rows)


def test_haversine_known_distance():
    distance = haversine_m(-8.0476, -34.8770, -7.9950, -34.8550)
    assert 5000 < float(distance) < 8000


def test_dbscan_finds_one_cluster():
    frame = _group((-8.05, -34.90), 10)
    hotspots, covered = cluster_group(frame, eps_m=150, min_samples=5)
    assert len(hotspots) == 1
    assert hotspots.iloc[0]["n_acidentes"] == 10
    assert covered == 1.0
    assert hotspots.iloc[0]["via_tipo"] == "Urbana"


def test_dbscan_separates_municipalities():
    frame = pd.concat(
        [
            _group((-8.05, -34.90), 10, municipio="2611606"),
            _group((-7.99, -34.85), 10, municipio="2609600"),
        ],
        ignore_index=True,
    )
    hotspots, summary = cluster_by_params(frame, eps_m=150, min_samples=5)
    assert len(hotspots) == 2
    assert summary["n_grupos"] == 2


def test_dbscan_rejects_groups_below_min_samples():
    frame = _group((-8.05, -34.90), 3)
    hotspots, covered = cluster_group(frame, eps_m=150, min_samples=5)
    assert hotspots.empty
    assert covered == 0.0


def test_match_hotspots_counts_overlap():
    current = pd.DataFrame(
        [{"uf": "PE", "codigo_ibge": "2611606", "lat": -8.05, "lng": -34.90},
         {"uf": "PE", "codigo_ibge": "2611606", "lat": -8.20, "lng": -35.00}]
    )
    previous = pd.DataFrame(
        [{"uf": "PE", "codigo_ibge": "2611606", "lat": -8.0501, "lng": -34.9001}]
    )
    stats = match_hotspots(current, previous)
    assert stats["n_casados"] == 1
    assert stats["pct_estavel"] == 50.0
