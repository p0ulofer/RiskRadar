"""Exportação da camada ``hotspots_renaest.json`` (schema próprio, base v2).

A camada é separada da PRF: ids, cortes de nível e metadados são calculados
apenas com dados do RENAEST. O schema é validado com ``jsonschema`` e o build
falha se o documento for inválido.
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .. import score as prf_score
from . import config

logger = logging.getLogger(__name__)

HOTSPOT_SCHEMA = {
    "type": "object",
    "required": [
        "id",
        "lat",
        "lng",
        "radius_m",
        "uf",
        "municipio",
        "codigo_ibge",
        "via_tipo",
        "n_acidentes",
        "mortos",
        "feridos_graves",
        "feridos_leves",
        "ilesos",
        "score",
        "level",
        "top_tipos",
        "fase_dia",
        "por_ano",
        "quality_flag",
    ],
    "properties": {
        "id": {"type": "string", "pattern": r"^[A-Z]{2}-\d{7}-\d{4}$"},
        "lat": {"type": "number", "minimum": -34, "maximum": 6},
        "lng": {"type": "number", "minimum": -75, "maximum": -33},
        "radius_m": {"type": "integer", "minimum": 100, "maximum": 500},
        "uf": {"type": "string", "minLength": 2, "maxLength": 2},
        "municipio": {"type": "string"},
        "codigo_ibge": {"type": "string", "pattern": r"^\d{7}$"},
        "via_tipo": {
            "enum": ["urbana", "municipal", "estadual", "federal", "nao_informado"]
        },
        "n_acidentes": {"type": "integer", "minimum": 1},
        "mortos": {"type": "integer", "minimum": 0},
        "feridos_graves": {"type": "integer", "minimum": 0},
        "feridos_leves": {"type": "integer", "minimum": 0},
        "ilesos": {"type": "integer", "minimum": 0},
        "score": {"type": "integer", "minimum": 1},
        "level": {"enum": ["baixo", "medio", "alto", "critico"]},
        "top_tipos": {
            "type": "array",
            "maxItems": 3,
            "items": {
                "type": "object",
                "required": ["nome", "n"],
                "properties": {
                    "nome": {"type": "string"},
                    "n": {"type": "integer", "minimum": 1},
                },
            },
        },
        "fase_dia": {"type": "object", "additionalProperties": {"type": "integer"}},
        "por_ano": {
            "type": "object",
            "additionalProperties": {"type": "integer"},
            "propertyNames": {"pattern": r"^\d{4}$"},
        },
        "quality_flag": {"enum": ["ok", "parcial"]},
    },
}

DOCUMENT_SCHEMA = {
    "type": "object",
    "required": ["meta", "hotspots"],
    "properties": {
        "meta": {
            "type": "object",
            "required": [
                "schema_version",
                "generated_at",
                "data_version",
                "fonte",
                "arquivo_origem",
                "ufs",
                "anos",
                "params",
                "cortes_nivel",
                "total_acidentes_considerados",
                "total_hotspots",
                "quality_por_uf",
                "limitacoes",
            ],
            "properties": {
                "schema_version": {"type": "integer", "minimum": 2},
                "generated_at": {"type": "string"},
                "data_version": {"type": "string", "pattern": r"^\d{8}-[0-9a-f]{8}$"},
                "fonte": {"enum": ["renaest"]},
                "arquivo_origem": {"type": "string"},
                "ufs": {"type": "array", "items": {"type": "string"}},
                "anos": {"type": "array", "items": {"type": "integer"}},
                "params": {"type": "object"},
                "cortes_nivel": {"type": "object"},
                "total_acidentes_considerados": {"type": "integer", "minimum": 0},
                "total_hotspots": {"type": "integer", "minimum": 0},
                "quality_por_uf": {
                    "type": "object",
                    "additionalProperties": {
                        "type": "object",
                        "required": ["veredito", "pct_coord_valida", "pct_coord_util"],
                        "properties": {
                            "veredito": {"enum": ["viavel", "parcial", "inviavel"]},
                            "pct_coord_valida": {"type": "number"},
                            "pct_coord_util": {"type": "number"},
                            "pct_coord_suspeita_entre_validas": {"type": "number"},
                            "anos_recentes": {"type": "array", "items": {"type": "integer"}},
                        },
                    },
                },
                "limitacoes": {"type": "array", "items": {"type": "string"}},
            },
        },
        "hotspots": {"type": "array", "items": HOTSPOT_SCHEMA},
    },
}


def validate_document(document: dict) -> None:
    """Valida o documento; levanta ``ValueError`` se inválido."""
    try:
        import jsonschema
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("jsonschema é obrigatório para validar a exportação") from exc
    try:
        jsonschema.validate(instance=document, schema=DOCUMENT_SCHEMA)
    except jsonschema.ValidationError as exc:
        raise ValueError(f"hotspots_renaest.json inválido: {exc.message}") from exc


def assign_ids(hotspots: pd.DataFrame) -> pd.DataFrame:
    """Ids estáveis ``UF-CÓDIGO_IBGE-NNNN``, ordenados por score no município."""
    work = hotspots.sort_values(
        ["uf", "codigo_ibge", "score", "n_acidentes", "lat"],
        ascending=[True, True, False, False, True],
    ).reset_index(drop=True)
    ranks = work.groupby(["uf", "codigo_ibge"], sort=False).cumcount() + 1
    work["id"] = [
        f"{uf}-{str(codigo).zfill(7)}-{rank:0{config.HOTSPOT_ID_DIGITS}d}"
        for uf, codigo, rank in zip(work["uf"], work["codigo_ibge"], ranks)
    ]
    return work


def _records(hotspots: pd.DataFrame) -> list[dict]:
    records = []
    for row in hotspots.to_dict("records"):
        records.append(
            {
                "id": row["id"],
                "lat": round(float(row["lat"]), config.COORD_DECIMALS),
                "lng": round(float(row["lng"]), config.COORD_DECIMALS),
                "radius_m": int(row["radius_m"]),
                "uf": str(row["uf"]),
                "municipio": str(row["municipio"]),
                "codigo_ibge": str(row["codigo_ibge"]).zfill(7),
                "via_tipo": str(row.get("via_tipo", "nao_informado")),
                "n_acidentes": int(row["n_acidentes"]),
                "mortos": int(row["mortos"]),
                "feridos_graves": int(row["feridos_graves"]),
                "feridos_leves": int(row["feridos_leves"]),
                "ilesos": int(row["ilesos"]),
                "score": int(row["score"]),
                "level": str(row["level"]),
                "top_tipos": list(row["top_tipos"]),
                "fase_dia": {str(k): int(v) for k, v in row["fase_dia"].items()},
                "por_ano": {str(k): int(v) for k, v in row["por_ano"].items()},
                "quality_flag": str(row["quality_flag"]),
            }
        )
    return records


def _params() -> dict:
    return {
        "eps_m": int(config.RECOMMENDED_EPS_M),
        "min_samples": int(config.RECOMMENDED_MIN_SAMPLES),
        "pesos": dict(config.SEVERITY_WEIGHTS),
        "cluster_por": "uf+codigo_ibge",
    }


def build_document(
    hotspots: pd.DataFrame,
    vereditos: pd.DataFrame,
    cuts: dict[str, float],
    ufs: list[str],
    years: list[int],
    total_accidents: int,
    arquivo_origem: str,
    limitacoes: list[str] | None = None,
    generated_at: datetime | None = None,
) -> dict:
    """Monta e valida o documento final."""
    flagged = assign_ids(hotspots)
    records = _records(flagged)
    generated = generated_at or datetime.now(timezone.utc)
    if generated.tzinfo is None:
        generated = generated.replace(tzinfo=timezone.utc)
    payload_hash = hashlib.sha256(
        json.dumps(
            {"hotspots": records, "params": _params()},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()[:8]

    quality = {}
    for _, row in vereditos.iterrows():
        uf = str(row["uf"])
        if uf not in ufs:
            continue
        quality[uf] = {
            "veredito": str(row["veredito"]),
            "pct_coord_valida": round(float(row.get("pct_coord_valida_total", 0.0)), 2),
            "pct_coord_util": round(float(row.get("pct_coord_util_recentes", 0.0)), 2),
            "pct_coord_suspeita_entre_validas": round(
                float(row.get("pct_coord_suspeita_entre_validas", 0.0)), 2
            ),
            "anos_recentes": [
                int(year)
                for year in str(row.get("anos_recentes_avaliados", "")).split(",")
                if str(year).strip().isdigit()
            ],
        }

    meta = {
        "schema_version": int(config.SCHEMA_VERSION),
        "generated_at": generated.isoformat().replace("+00:00", "Z"),
        "data_version": f"{generated.strftime('%Y%m%d')}-{payload_hash}",
        "fonte": "renaest",
        "arquivo_origem": Path(arquivo_origem).name,
        "ufs": sorted(ufs),
        "anos": [min(years), max(years)] if years else [],
        "params": _params(),
        "cortes_nivel": {
            "medio": round(float(cuts.get("medio", 0.0)), 2),
            "alto": round(float(cuts.get("alto", 0.0)), 2),
            "critico": round(float(cuts.get("critico", 0.0)), 2),
        },
        "total_acidentes_considerados": int(total_accidents),
        "total_hotspots": len(records),
        "quality_por_uf": quality,
        "limitacoes": limitacoes or [],
    }
    document = {"meta": meta, "hotspots": records}
    validate_document(document)
    return document


def assign_levels(hotspots: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, float]]:
    """Níveis por percentis calculados **somente** entre os hotspots RENAEST."""
    work = hotspots.copy()
    if work.empty:
        work["level"] = pd.Series(dtype=str)
        return work, {"medio": 0.0, "alto": 0.0, "critico": 0.0}
    cuts = prf_score.compute_level_cuts(work["score"])
    work["level"] = [prf_score.level_for_score(float(value), cuts) for value in work["score"]]
    return work, cuts


def write_document(document: dict, path: str | Path = config.HOTSPOTS_OUT) -> dict:
    """Grava o JSON e devolve o caminho e o tamanho."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(document, ensure_ascii=False, separators=(",", ":"))
    target.write_text(payload, encoding="utf-8")
    size = target.stat().st_size
    if size > config.MAX_JSON_BYTES_WARN:
        logger.warning("hotspots_renaest.json tem %.1f MB", size / 1_048_576)
    logger.info("Exportado %s (%d hotspots, %.2f MB)", target, len(document["hotspots"]), size / 1_048_576)
    return {
        "path": str(target),
        "size_bytes": size,
        "n_hotspots": len(document["hotspots"]),
    }
