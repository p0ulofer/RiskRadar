"""Conversão e cache em disco das tabelas do RENAEST.

O CSV de acidentes tem ~2,7 GB descomprimido e o de vítimas ~1,8 GB. Para não
carregar tudo em memória, o arquivo é lido em blocos, filtrado para o Nordeste
e convertido para tipos compactos. Cada UF vira um pickle compactado em
``pipeline/data/cache/renaest/`` (diretório ignorado pelo Git).
"""

from __future__ import annotations

import logging
import shutil
import zipfile
from pathlib import Path
from typing import Iterable, Iterator

import pandas as pd

from . import config
from .clean import clean_text, normalize_categorical, parse_number

logger = logging.getLogger(__name__)

# Mapeamento dos cabeçalhos reais da publicação 2026 para nomes estáveis.
ACCIDENT_RENAME = {
    "num_acidente": "num_acidente",
    "chv_localidade": "chv_localidade",
    "data_acidente": "data_sinistro",
    "uf_acidente": "uf",
    "ano_acidente": "ano",
    "mes_acidente": "mes",
    "codigo_ibge": "codigo_ibge",
    "dia_semana": "dia_semana",
    "fase_dia": "fase_dia",
    "tp_acidente": "tipo_sinistro",
    "cond_meteorologica": "cond_meteorologica",
    "end_acidente": "endereco",
    "bairro_acidente": "bairro",
    "km_via_acidente": "km_via",
    "latitude_acidente": "latitude",
    "longitude_acidente": "longitude",
    "hora_acidente": "hora",
    "tp_rodovia": "tp_rodovia",
    "cond_pista": "cond_pista",
    "tp_cruzamento": "tp_cruzamento",
    "tp_pavimento": "tp_pavimento",
    "tp_curva": "tp_curva",
    "lim_velocidade": "lim_velocidade",
    "tp_pista": "tp_pista",
    "qtde_acidente": "qtde_acidente",
    "qtde_acid_com_obitos": "qtde_com_obitos",
    "qtde_envolvidos": "qtde_envolvidos",
    "qtde_feridosilesos": "qtde_feridosilesos",
    "qtde_obitos": "qtde_obitos",
}

VICTIM_RENAME = {
    "num_acidente": "num_acidente",
    "chv_localidade": "chv_localidade",
    "data_acidente": "data_sinistro",
    "uf_acidente": "uf",
    "ano_acidente": "ano",
    "mes_acidente": "mes",
    "faixa_idade": "faixa_idade",
    "genero": "genero",
    "tp_envolvido": "tp_envolvido",
    "gravidade_lesao": "gravidade_lesao",
    "equip_seguranca": "equip_seguranca",
    "ind_motorista": "ind_motorista",
    "susp_alcool": "susp_alcool",
    "qtde_envolvidos": "qtde_envolvidos",
    "qtde_feridosilesos": "qtde_feridosilesos",
    "qtde_obitos": "qtde_obitos",
}

ACCIDENT_USECOLS = [
    "num_acidente",
    "data_acidente",
    "uf_acidente",
    "ano_acidente",
    "mes_acidente",
    "codigo_ibge",
    "fase_dia",
    "tp_acidente",
    "cond_meteorologica",
    "end_acidente",
    "km_via_acidente",
    "latitude_acidente",
    "longitude_acidente",
    "tp_rodovia",
    "cond_pista",
    "tp_pista",
    "qtde_acid_com_obitos",
    "qtde_envolvidos",
    "qtde_feridosilesos",
    "qtde_obitos",
]

VICTIM_USECOLS = [
    "num_acidente",
    "uf_acidente",
    "ano_acidente",
    "gravidade_lesao",
    "qtde_envolvidos",
    "qtde_feridosilesos",
    "qtde_obitos",
]

ACCIDENT_OUTPUT_COLUMNS = [
    "num_acidente",
    "uf",
    "ano",
    "mes",
    "codigo_ibge",
    "data_sinistro",
    "fase_dia",
    "tipo_sinistro",
    "cond_meteorologica",
    "km_via",
    "latitude",
    "longitude",
    "tp_rodovia",
    "via_tipo",
    "cond_pista",
    "tp_pista",
    "qtde_envolvidos",
    "qtde_feridosilesos",
    "qtde_obitos",
    "qtde_com_obitos",
]

# Prefixos de logradouro que indicam via urbana quando tp_rodovia=MUNICIPAL.
URBAN_PREFIXES = (
    "RUA ",
    "R ",
    "AV ",
    "AVENIDA ",
    "TRAVESSA ",
    "TV ",
    "ALAMEDA ",
    "PRACA ",
    "PRAÇA ",
)


def _rename(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    work = df.rename(columns=mapping)
    # Colunas não mapeadas são descartadas no recorte final; mantê-las aqui
    # ajuda a inspecionar o cabeçalho real antes da seleção.
    return work


def derive_via_tipo(tp_rodovia: pd.Series, endereco: pd.Series | None = None) -> pd.Series:
    """Normaliza ``tp_rodovia`` e distingue via urbana de municipal/estadual.

    Regra simples e auditável:
    - ESTADUAL -> ``estadual``
    - FEDERAL -> ``federal``
    - MUNICIPAL + logradouro urbano (RUA/AV/...) -> ``urbana``
    - MUNICIPAL sem logradouro urbano -> ``municipal``
    - ausente/desconhecido -> ``nao_informado``
    """
    road = normalize_categorical(tp_rodovia).str.upper()
    result = pd.Series("nao_informado", index=road.index, dtype=object)
    result.loc[road.str.contains("ESTADUAL", na=False)] = "estadual"
    result.loc[road.str.contains("FEDERAL", na=False)] = "federal"
    municipal = road.str.contains("MUNICIPAL", na=False)
    result.loc[municipal] = "municipal"
    if endereco is not None and municipal.any():
        end = clean_text(endereco).str.upper()
        urban = end.str.startswith(URBAN_PREFIXES, na=False)
        result.loc[municipal & urban] = "urbana"
    return result


def convert_accidents_chunk(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza um bloco de acidentes e deriva colunas de análise."""
    work = _rename(df, ACCIDENT_RENAME)
    for column in ACCIDENT_OUTPUT_COLUMNS:
        if column not in work.columns:
            work[column] = pd.NA
    work["uf"] = work["uf"].astype(str).str.strip().str.upper()
    work["ano"] = pd.to_numeric(work["ano"], errors="coerce").astype("Int64")
    work["mes"] = pd.to_numeric(work["mes"], errors="coerce").astype("Int64")
    work["codigo_ibge"] = clean_text(work["codigo_ibge"])
    work["data_sinistro"] = pd.to_datetime(
        clean_text(work["data_sinistro"]), errors="coerce", format="mixed"
    )
    work["latitude"] = parse_number(work["latitude"]).astype("float64")
    work["longitude"] = parse_number(work["longitude"]).astype("float64")
    work["km_via"] = parse_number(work["km_via"]).astype("float32")
    for column in ("qtde_envolvidos", "qtde_feridosilesos", "qtde_obitos", "qtde_com_obitos"):
        work[column] = parse_number(work[column]).fillna(0).round().astype("int32")
    work["num_acidente"] = pd.to_numeric(work["num_acidente"], errors="coerce").astype("Int64")
    work["tp_rodovia"] = normalize_categorical(work["tp_rodovia"]).str.upper()
    endereco = work["endereco"] if "endereco" in work.columns else None
    work["via_tipo"] = derive_via_tipo(work["tp_rodovia"], endereco)
    for column in ("fase_dia", "tipo_sinistro", "cond_meteorologica", "cond_pista", "tp_pista"):
        work[column] = normalize_categorical(work[column]).str.upper()
    work = work.loc[work["uf"].isin(config.NORTHEAST_UFS) & work["ano"].notna()].copy()
    work["ano"] = work["ano"].astype("int16")
    work["mes"] = work["mes"].fillna(0).astype("int8")
    for column in ("uf", "codigo_ibge", "fase_dia", "tipo_sinistro", "cond_meteorologica", "tp_rodovia", "via_tipo", "cond_pista", "tp_pista"):
        work[column] = work[column].astype("category")
    return work.loc[:, ACCIDENT_OUTPUT_COLUMNS].reset_index(drop=True)


def convert_victims_chunk(df: pd.DataFrame) -> pd.DataFrame:
    work = _rename(df, VICTIM_RENAME)
    work["uf"] = work["uf"].astype(str).str.strip().str.upper()
    work["ano"] = pd.to_numeric(work["ano"], errors="coerce")
    for column in ("qtde_envolvidos", "qtde_feridosilesos", "qtde_obitos"):
        if column not in work.columns:
            work[column] = 0
        work[column] = parse_number(work[column]).fillna(0).round().astype("int32")
    work["num_acidente"] = pd.to_numeric(work["num_acidente"], errors="coerce").astype("Int64")
    work["gravidade_lesao"] = normalize_categorical(work["gravidade_lesao"]).str.upper()
    lesion = work["gravidade_lesao"]
    work["flag_grave"] = lesion.str.contains("GRAVE", na=False).astype("int32")
    work["flag_leve"] = lesion.str.contains("LEVE", na=False).astype("int32")
    work["flag_ileso"] = lesion.str.contains("ILESO", na=False).astype("int32")
    work["flag_fatal"] = lesion.str.contains("FATAL|OBITO|MORTE", na=False).astype("int32")
    work = work.loc[work["uf"].isin(config.NORTHEAST_UFS) & work["ano"].notna()].copy()
    work["ano"] = work["ano"].astype("int16")
    return work


def iter_chunks(
    zip_path: Path,
    member_name: str,
    chunksize: int = 500_000,
    usecols: list[str] | None = None,
    encoding: str = "utf-8-sig",
    delimiter: str = ";",
    engine: str = "c",
) -> Iterator[pd.DataFrame]:
    """Itera blocos de um CSV dentro do ZIP sem extrair o arquivo inteiro."""
    with zipfile.ZipFile(zip_path) as archive:
        with archive.open(member_name) as handle:
            for chunk in pd.read_csv(
                handle,
                sep=delimiter,
                encoding=encoding,
                dtype=str,
                keep_default_na=False,
                na_values=[],
                chunksize=chunksize,
                usecols=usecols,
                engine=engine,
                on_bad_lines="warn",
            ):
                yield chunk


def _uf_cache_path(base: Path, kind: str, uf: str, part: int) -> Path:
    path = base / kind / f"uf={uf}"
    path.mkdir(parents=True, exist_ok=True)
    return path / f"part-{part:04d}.pkl"


def build_accident_cache(
    zip_path: Path,
    member_name: str,
    cache_dir: str | Path = config.RENAEST_CSV_CACHE,
    chunksize: int = 500_000,
    force: bool = False,
) -> dict:
    """Filtra o CSV de acidentes para o NE e grava um pickle por UF."""
    base = Path(cache_dir)
    merged_dir = base / "acidentes"
    if force and merged_dir.exists():
        shutil.rmtree(merged_dir)
    if all((merged_dir / f"acidentes_{uf}.pkl").exists() for uf in config.NORTHEAST_UFS):
        logger.info("Cache de acidentes já existe em %s", merged_dir)
        return {"cache": str(merged_dir), "reutilizado": True}

    parts_dir = base / "_parts_acidentes"
    if parts_dir.exists():
        shutil.rmtree(parts_dir)
    counts: dict[str, int] = {}
    for chunk_index, chunk in enumerate(
        iter_chunks(zip_path, member_name, chunksize=chunksize, usecols=ACCIDENT_USECOLS)
    ):
        converted = convert_accidents_chunk(chunk)
        if converted.empty:
            continue
        for uf, group in converted.groupby("uf", sort=False):
            target = _uf_cache_path(parts_dir, "", uf, chunk_index)
            group.to_pickle(target)
            counts[uf] = counts.get(uf, 0) + len(group)
        if chunk_index % 10 == 0:
            logger.info(
                "Acidentes: bloco %d, %d registros no NE até aqui",
                chunk_index,
                sum(counts.values()),
            )
    merged_dir.mkdir(parents=True, exist_ok=True)
    for uf in config.NORTHEAST_UFS:
        parts = sorted((parts_dir / f"uf={uf}").glob("part-*.pkl")) if (parts_dir / f"uf={uf}").exists() else []
        if not parts:
            continue
        frames = [pd.read_pickle(part) for part in parts]
        merged = pd.concat(frames, ignore_index=True)
        merged.to_pickle(merged_dir / f"acidentes_{uf}.pkl")
        logger.info("Acidentes %s: %d registros", uf, len(merged))
    shutil.rmtree(parts_dir, ignore_errors=True)
    return {"cache": str(merged_dir), "registros_por_uf": counts, "reutilizado": False}


def load_accident_uf(uf: str, cache_dir: str | Path = config.RENAEST_CSV_CACHE) -> pd.DataFrame:
    path = Path(cache_dir) / "acidentes" / f"acidentes_{uf}.pkl"
    if not path.exists():
        raise FileNotFoundError(f"Cache de acidentes da UF {uf} não encontrado em {path}")
    return pd.read_pickle(path)


def build_victim_cache(
    zip_path: Path,
    member_name: str,
    cache_dir: str | Path = config.RENAEST_CSV_CACHE,
    chunksize: int = 500_000,
    force: bool = False,
) -> dict:
    """Agrega vítimas por acidente/UF e grava um pickle por UF.

    A tabela ``Vitimas`` tem uma linha por pessoa envolvida; para comparar com
    ``Sinistros`` (uma linha por acidente) somamos ``qtde_obitos`` e
    ``qtde_feridosilesos`` por ``num_acidente``.
    """
    base = Path(cache_dir)
    target_dir = base / "vitimas"
    if force and target_dir.exists():
        shutil.rmtree(target_dir)
    if all((target_dir / f"vitimas_{uf}.pkl").exists() for uf in config.NORTHEAST_UFS):
        logger.info("Cache de vítimas já existe em %s", target_dir)
        return {"cache": str(target_dir), "reutilizado": True}

    parts_dir = base / "_parts_vitimas"
    if parts_dir.exists():
        shutil.rmtree(parts_dir)
    for chunk_index, chunk in enumerate(
        iter_chunks(zip_path, member_name, chunksize=chunksize, usecols=VICTIM_USECOLS)
    ):
        converted = convert_victims_chunk(chunk)
        if converted.empty:
            continue
        for uf, group in converted.groupby("uf", sort=False):
            agg = (
                group.groupby("num_acidente", dropna=True)
                .agg(
                    n_linhas=("num_acidente", "size"),
                    obitos=("qtde_obitos", "sum"),
                    feridos_ilesos=("qtde_feridosilesos", "sum"),
                    envolvidos=("qtde_envolvidos", "sum"),
                    graves=("flag_grave", "sum"),
                    leves=("flag_leve", "sum"),
                    ilesos=("flag_ileso", "sum"),
                    fatais=("flag_fatal", "sum"),
                )
                .reset_index()
            )
            target = _uf_cache_path(parts_dir, "", uf, chunk_index)
            agg.to_pickle(target)
    target_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    for uf in config.NORTHEAST_UFS:
        uf_dir = parts_dir / f"uf={uf}"
        if not uf_dir.exists():
            continue
        parts = sorted(uf_dir.glob("part-*.pkl"))
        frames = [pd.read_pickle(part) for part in parts]
        if not frames:
            continue
        merged = (
            pd.concat(frames, ignore_index=True)
            .groupby("num_acidente", dropna=True)
            .agg(
                n_linhas=("n_linhas", "sum"),
                obitos=("obitos", "sum"),
                feridos_ilesos=("feridos_ilesos", "sum"),
                envolvidos=("envolvidos", "sum"),
                graves=("graves", "sum"),
                leves=("leves", "sum"),
                ilesos=("ilesos", "sum"),
                fatais=("fatais", "sum"),
            )
            .reset_index()
        )
        merged.to_pickle(target_dir / f"vitimas_{uf}.pkl")
        counts[uf] = int(len(merged))
        logger.info("Vítimas %s: %d acidentes", uf, len(merged))
    shutil.rmtree(parts_dir, ignore_errors=True)
    return {"cache": str(target_dir), "acidentes_por_uf": counts, "reutilizado": False}


def load_victim_uf(uf: str, cache_dir: str | Path = config.RENAEST_CSV_CACHE) -> pd.DataFrame:
    path = Path(cache_dir) / "vitimas" / f"vitimas_{uf}.pkl"
    if not path.exists():
        raise FileNotFoundError(f"Cache de vítimas da UF {uf} não encontrado em {path}")
    return pd.read_pickle(path)


def build_localidade_map(
    zip_path: Path,
    member_name: str,
    cache_dir: str | Path = config.RENAEST_CSV_CACHE,
) -> pd.DataFrame:
    """Mapa código IBGE -> nome do município/UF (uma linha por município)."""
    base = Path(cache_dir)
    target = base / "localidade.pkl"
    if target.exists():
        return pd.read_pickle(target)
    with zipfile.ZipFile(zip_path) as archive:
        with archive.open(member_name) as handle:
            df = pd.read_csv(
                handle,
                sep=";",
                encoding="utf-8-sig",
                dtype=str,
                keep_default_na=False,
                na_values=[],
                engine="python",
            )
    work = df.rename(
        columns={
            "codigo_ibge": "codigo_ibge",
            "municipio": "municipio",
            "uf": "uf",
            "regiao": "regiao",
            "qtde_habitantes": "habitantes",
            "frota_total": "frota_total",
        }
    )
    work["codigo_ibge"] = clean_text(work["codigo_ibge"])
    work["uf"] = work["uf"].astype(str).str.strip().str.upper()
    work["municipio"] = clean_text(work["municipio"]).str.upper()
    work = work.loc[work["uf"].isin(config.NORTHEAST_UFS)]
    work = work.drop_duplicates(subset=["codigo_ibge"], keep="first")
    result = work.loc[:, ["codigo_ibge", "municipio", "uf"]].reset_index(drop=True)
    base.mkdir(parents=True, exist_ok=True)
    result.to_pickle(target)
    return result
