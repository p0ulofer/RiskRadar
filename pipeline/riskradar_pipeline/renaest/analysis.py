"""Orquestração do estudo RENAEST: métricas, clusters, veredito e relatório.

O fluxo é reproduzível a partir do ZIP oficial:

1. ``construir_caches`` filtra o CSV gigante para o Nordeste (cache local);
2. ``preparar_uf`` valida coordenadas, marca suspeitas e agrega vítimas;
3. ``rodar_metricas`` grava os CSVs de ``docs/renaest_metricas``;
4. ``rodar_clusters`` compara parâmetros e mede estabilidade;
5. ``gerar_camada`` monta o ``hotspots_renaest.json``;
6. ``gerar_relatorio`` escreve o Markdown e os PNGs.
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, metrics
from .clean import (
    add_score,
    coordenada_valida,
    marcar_coordenadas_suspeitas,
)
from .cluster import cluster_by_params, match_hotspots
from .export import assign_levels
from .prepare import (
    build_accident_cache,
    build_localidade_map,
    build_victim_cache,
    load_accident_uf,
    load_victim_uf,
)
from .verdict import classificar_uf, ufs_utilizaveis

logger = logging.getLogger(__name__)

PREPARED_DIR = config.RENAEST_CSV_CACHE / "prepared"


def _numeric(df: pd.DataFrame, column: str) -> pd.Series:
    """Coluna numérica preenchida com zero quando ausente (evita quebrar UF)."""
    if column not in df.columns:
        return pd.Series(0, index=df.index)
    return pd.to_numeric(df[column], errors="coerce").fillna(0)


def construir_caches(zip_path: Path, inventory, force: bool = False) -> dict:
    """Constrói caches de acidentes, vítimas e localidades."""
    tables = inventory.tables
    result = {}
    result["acidentes"] = build_accident_cache(
        zip_path, tables["sinistros"], force=force
    )
    result["vitimas"] = build_victim_cache(zip_path, tables["vitimas"], force=force)
    result["localidade"] = build_localidade_map(zip_path, tables["localidade"])
    return result


def preparar_uf(uf: str, localidade: pd.DataFrame | None = None) -> pd.DataFrame:
    """Carrega o cache da UF, valida coordenadas e agrega vítimas."""
    df = load_accident_uf(uf)
    if df.empty:
        return df
    if localidade is None:
        localidade = pd.DataFrame(columns=["codigo_ibge", "municipio", "uf"])
    df = df.copy()
    df["codigo_ibge"] = df["codigo_ibge"].astype(str).str.strip()
    name_map = (
        localidade.loc[localidade["uf"] == uf]
        .set_index("codigo_ibge")["municipio"]
        .to_dict()
    )
    df["municipio"] = df["codigo_ibge"].map(name_map).fillna("")

    numeric, in_brazil, in_uf = coordenada_valida(
        df["latitude"], df["longitude"], df["uf"]
    )
    df["coord_numerica"] = numeric
    df["coord_brasil"] = in_brazil
    df["coord_valida"] = in_uf
    df = marcar_coordenadas_suspeitas(
        df, lat_col="latitude", lng_col="longitude", group_col="codigo_ibge"
    )
    df["coord_util"] = df["coord_valida"] & ~df["coord_suspeita"]

    df["mortos"] = df["qtde_obitos"].clip(lower=0).astype(int)
    df["com_obito"] = df["mortos"] > 0
    df["feridos_total_sinistro"] = df["qtde_feridosilesos"].clip(lower=0).astype(int)
    df["gravidade_utilizavel"] = (
        df["qtde_obitos"].notna()
        & df["qtde_feridosilesos"].notna()
        & (df["qtde_obitos"].ge(0))
        & ((df["qtde_obitos"] > 0) == (df["qtde_com_obitos"] == 1))
    )

    # Vítimas: agregação por acidente (uma linha por pessoa na origem).
    try:
        vitimas = load_victim_uf(uf)
    except FileNotFoundError:
        vitimas = pd.DataFrame(columns=["num_acidente"])
    vitimas = vitimas.rename(
        columns={
            "obitos": "vit_obitos",
            "feridos_ilesos": "vit_feridos_ilesos",
            "graves": "vit_graves",
            "leves": "vit_leves",
            "ilesos": "vit_ilesos",
            "fatais": "vit_fatais",
            "n_linhas": "vit_linhas",
        }
    )
    df = df.merge(vitimas, on="num_acidente", how="left", validate="many_to_one")
    df["feridos_graves"] = _numeric(df, "vit_graves").astype(int)
    leves = _numeric(df, "vit_leves").astype(int)
    # Sem detalhe de gravidade por vítima, o total de feridos do sinistro entra
    # como feridos leves (não inventa gravidade que a fonte não informa).
    fallback = (df["feridos_total_sinistro"] - df["feridos_graves"]).clip(lower=0)
    df["feridos_leves"] = np.maximum(leves, fallback).astype(int)
    df["ilesos"] = _numeric(df, "vit_ilesos").astype(int)
    df["feridos"] = df["feridos_graves"] + df["feridos_leves"]
    df["tem_vinculo_vitimas"] = _numeric(df, "vit_linhas").astype(int) > 0
    df = add_score(df)
    return df


def salvar_preparado(df: pd.DataFrame, uf: str) -> Path:
    PREPARED_DIR.mkdir(parents=True, exist_ok=True)
    target = PREPARED_DIR / f"preparado_{uf}.pkl"
    # Categorias com ordens diferentes por UF quebram o concat; usa string.
    save = df.copy()
    for column in ("uf", "codigo_ibge", "fase_dia", "tipo_sinistro", "cond_meteorologica", "tp_rodovia", "via_tipo", "cond_pista", "tp_pista"):
        if column in save.columns:
            save[column] = save[column].astype(str)
    save.to_pickle(target)
    return target


def carregar_preparado(uf: str) -> pd.DataFrame:
    target = PREPARED_DIR / f"preparado_{uf}.pkl"
    if not target.exists():
        raise FileNotFoundError(f"Cache preparado da UF {uf} não encontrado: {target}")
    return pd.read_pickle(target)


def relacao_vitimas(df: pd.DataFrame) -> dict:
    """Compara os totais de vítimas de Sinistros e Vitimas por num_acidente."""
    merged = df.drop_duplicates(subset=["num_acidente"])
    com_vitimas = merged["tem_vinculo_vitimas"]
    result = {
        "uf": str(df["uf"].iloc[0]) if len(df) else "",
        "n_sinistros": int(len(merged)),
        "n_com_vinculo_vitimas": int(com_vitimas.sum()),
        "pct_com_vinculo_vitimas": round(100.0 * com_vitimas.mean(), 2) if len(merged) else 0.0,
        "n_linhas_vitimas": int(_numeric(merged, "vit_linhas").sum()),
        "soma_obitos_sinistros": int(_numeric(merged, "qtde_obitos").sum()),
        "soma_obitos_vitimas": int(_numeric(merged, "vit_obitos").sum()),
        "soma_feridos_sinistros": int(_numeric(merged, "qtde_feridosilesos").sum()),
        "soma_feridos_vitimas": int(_numeric(merged, "vit_feridos_ilesos").sum()),
        "n_obitos_divergentes": int(
            (
                _numeric(merged, "qtde_obitos")
                != _numeric(merged, "vit_obitos")
            ).sum()
        ),
        "n_sinistros_sem_vitimas": int((~com_vitimas).sum()),
    }
    return result


def rodar_metricas(
    ufs: list[str] | None = None,
    out_dir: Path = config.METRICS_DIR,
    localidade: pd.DataFrame | None = None,
) -> dict[str, pd.DataFrame]:
    """Calcula e grava os CSVs da Fase 2. Também prepara os caches por UF."""
    ufs = ufs or config.NORTHEAST_UFS
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    metricas_frames = []
    resumos = []
    via_rodovia = []
    via_tipo = []
    tipo_sinistro = []
    fase_dia = []
    nao_informado = []
    cobertura = []
    relacoes = []
    coords = []

    for uf in ufs:
        logger.info("Preparando UF %s", uf)
        df = preparar_uf(uf, localidade=localidade)
        if df.empty:
            logger.warning("UF %s sem registros no cache", uf)
            continue
        salvar_preparado(df, uf)
        metricas_uf = metrics.metricas_por_uf_ano(df)
        metricas_frames.append(metricas_uf)
        resumos.append(metrics.resumo_por_uf(metricas_uf))
        via_rodovia.append(metrics.distribuicao_categoria(df, "tp_rodovia"))
        via_tipo.append(metrics.distribuicao_categoria(df, "via_tipo"))
        tipo_sinistro.append(metrics.distribuicao_categoria(df, "tipo_sinistro"))
        fase_dia.append(metrics.distribuicao_categoria(df, "fase_dia"))
        for column in ("tp_rodovia", "via_tipo", "tipo_sinistro", "fase_dia"):
            table = metrics.pct_nao_informado(df, column)
            table["campo"] = column
            nao_informado.append(table)
        cobertura.append(metrics.cobertura_municipal(df))
        relacoes.append(relacao_vitimas(df))
        coords.append(
            {
                "uf": uf,
                "n_sinistros": int(len(df)),
                "pct_coord_numerica": round(100.0 * df["coord_numerica"].mean(), 2),
                "pct_coord_brasil": round(100.0 * df["coord_brasil"].mean(), 2),
                "pct_coord_valida": round(100.0 * df["coord_valida"].mean(), 2),
                "n_coord_suspeita": int((df["coord_valida"] & df["coord_suspeita"]).sum()),
                "pct_coord_suspeita_entre_validas": round(
                    100.0
                    * (df["coord_valida"] & df["coord_suspeita"]).sum()
                    / max(int(df["coord_valida"].sum()), 1),
                    2,
                ),
                "pct_coord_util": round(100.0 * df["coord_util"].mean(), 2),
                "n_coord_util": int(df["coord_util"].sum()),
                "pct_sem_vitimas_vinculadas": round(
                    100.0 * (1 - df["tem_vinculo_vitimas"].mean()), 2
                ),
            }
        )

    metricas = pd.concat(metricas_frames, ignore_index=True) if metricas_frames else pd.DataFrame()
    resumo = pd.concat(resumos, ignore_index=True) if resumos else pd.DataFrame()
    tabelas = {
        "metricas_por_uf_ano": metricas,
        "resumo_por_uf": resumo,
        "distribuicao_tp_rodovia": pd.concat(via_rodovia, ignore_index=True) if via_rodovia else pd.DataFrame(),
        "distribuicao_via_tipo": pd.concat(via_tipo, ignore_index=True) if via_tipo else pd.DataFrame(),
        "distribuicao_tipo_sinistro": pd.concat(tipo_sinistro, ignore_index=True) if tipo_sinistro else pd.DataFrame(),
        "distribuicao_fase_dia": pd.concat(fase_dia, ignore_index=True) if fase_dia else pd.DataFrame(),
        "nao_informado": pd.concat(nao_informado, ignore_index=True) if nao_informado else pd.DataFrame(),
        "cobertura_municipal": pd.concat(cobertura, ignore_index=True) if cobertura else pd.DataFrame(),
        "coordenadas_por_uf": pd.DataFrame(coords),
        "vitimas_relacao": pd.DataFrame(relacoes),
    }
    if not metricas.empty:
        tabelas["quedas_abruptas"] = metrics.anos_com_queda_abrupta(metricas)
    vereditos = classificar_uf(metricas) if not metricas.empty else pd.DataFrame()
    if not vereditos.empty and not resumo.empty:
        vereditos = vereditos.merge(
            resumo[["uf", "pct_coord_valida_total", "pct_coord_suspeita_entre_validas"]],
            on="uf",
            how="left",
        )
    tabelas["veredito_por_uf"] = vereditos
    for name, table in tabelas.items():
        if table is not None and not table.empty:
            table.to_csv(out_dir / f"{name}.csv", index=False)
    logger.info("Métricas gravadas em %s", out_dir)
    return tabelas


def _cluster_input(df: pd.DataFrame) -> pd.DataFrame:
    """Somente coordenadas válidas, não suspeitas, com município identificado."""
    work = df.loc[
        df["coord_util"]
        & df["codigo_ibge"].astype(str).str.fullmatch(r"\d{7}")
        & df["municipio"].astype(str).ne("")
        & df["via_tipo"].astype(str).ne("federal")
    ].copy()
    work["codigo_ibge"] = work["codigo_ibge"].astype(str)
    return work


def comparar_parametros_por_ano(
    ufs: list[str] | None = None,
) -> tuple[pd.DataFrame, dict[tuple[int, int], pd.DataFrame]]:
    """Compara eps/min_samples por UF e ano (estabilidade ano a ano)."""
    ufs = ufs or config.NORTHEAST_UFS
    rows = []
    hotspots_by_param: dict[tuple[int, int], list[pd.DataFrame]] = {}
    for uf in ufs:
        try:
            df = carregar_preparado(uf)
        except FileNotFoundError:
            continue
        work = _cluster_input(df)
        if work.empty:
            continue
        for ano, year_df in work.groupby("ano", sort=True):
            for eps_m in config.DBSCAN_EPS_OPTIONS_M:
                for min_samples in config.DBSCAN_MIN_SAMPLES_OPTIONS:
                    hotspots, summary = cluster_by_params(
                        year_df, eps_m=eps_m, min_samples=min_samples
                    )
                    if not hotspots.empty:
                        hotspots["ano"] = int(ano)
                    key = (eps_m, min_samples)
                    hotspots_by_param.setdefault(key, []).append(hotspots)
                    rows.append(
                        {
                            "uf": uf,
                            "ano": int(ano),
                            "eps_m": eps_m,
                            "min_samples": min_samples,
                            "n_hotspots": summary["n_hotspots"],
                            "pct_sinistros_em_hotspots": round(summary["pct_dentro"] * 100, 2),
                            "sinistros_em_hotspots": int(
                                hotspots["n_acidentes"].sum() if not hotspots.empty else 0
                            ),
                        }
                    )
    comparison = pd.DataFrame(rows)
    combined = {
        key: pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        for key, frames in hotspots_by_param.items()
    }
    return comparison, combined


def estabilidade_por_parametro(
    combined: dict[tuple[int, int], pd.DataFrame],
) -> pd.DataFrame:
    """% de hotspots de um ano que reaparecem no ano anterior, por UF."""
    rows = []
    for (eps_m, min_samples), hotspots in combined.items():
        if hotspots.empty:
            continue
        years = sorted(hotspots["ano"].unique())
        for uf, group in hotspots.groupby("uf"):
            for previous, current in zip(years, years[1:]):
                stats = match_hotspots(
                    group[group["ano"] == current], group[group["ano"] == previous]
                )
                rows.append(
                    {
                        "eps_m": eps_m,
                        "min_samples": min_samples,
                        "uf": uf,
                        "ano_anterior": int(previous),
                        "ano": int(current),
                        **stats,
                    }
                )
    return pd.DataFrame(rows)


def rodar_clusters(
    ufs: list[str] | None = None,
    out_dir: Path = config.METRICS_DIR,
) -> dict[str, pd.DataFrame]:
    """Executa a Fase 3 e grava comparação, estabilidade e hotspots recomendados."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    comparison, combined = comparar_parametros_por_ano(ufs)
    stability = estabilidade_por_parametro(combined)

    # Resumo por parâmetro (todas as UFs/anos).
    if not comparison.empty:
        summary = (
            comparison.groupby(["eps_m", "min_samples"], sort=True)
            .agg(
                n_hotspots=("n_hotspots", "sum"),
                sinistros_em_hotspots=("sinistros_em_hotspots", "sum"),
                pct_medio_sinistros_em_hotspots=("pct_sinistros_em_hotspots", "mean"),
            )
            .reset_index()
        )
    else:
        summary = pd.DataFrame()

    comparison.to_csv(out_dir / "cluster_comparacao.csv", index=False)
    stability.to_csv(out_dir / "cluster_estabilidade.csv", index=False)
    summary.to_csv(out_dir / "cluster_resumo_parametros.csv", index=False)

    # Camada final: recomendado, todos os anos juntos (por_ano preserva a série).
    rows = []
    total = 0
    for uf in ufs or config.NORTHEAST_UFS:
        try:
            df = carregar_preparado(uf)
        except FileNotFoundError:
            continue
        work = _cluster_input(df)
        if work.empty:
            continue
        hotspots, summary_uf = cluster_by_params(
            work,
            eps_m=config.RECOMMENDED_EPS_M,
            min_samples=config.RECOMMENDED_MIN_SAMPLES,
        )
        total += int(hotspots["n_acidentes"].sum() if not hotspots.empty else 0)
        if not hotspots.empty:
            rows.append(hotspots)
    final = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    if not final.empty:
        final, cuts = assign_levels(final)
        final.to_pickle(out_dir / "hotspots_recomendado.pkl")
    else:
        cuts = {"medio": 0.0, "alto": 0.0, "critico": 0.0}
    logger.info("Clusterização: %d hotspots na camada final", len(final))
    return {
        "comparacao": comparison,
        "estabilidade": stability,
        "resumo_parametros": summary,
        "hotspots": final,
        "cortes": cuts,
        "total_sinistros_em_hotspots": total,
    }


def gerar_camada(
    hotspots: pd.DataFrame,
    vereditos: pd.DataFrame,
    cuts: dict[str, float],
    total_accidents: int,
    arquivo_origem: str,
    out_path: Path = config.HOTSPOTS_OUT,
) -> dict:
    """Filtra UFs utilizáveis, marca parciais e grava o JSON validado."""
    from .export import build_document, write_document

    allowed = ufs_utilizaveis(vereditos)
    partial = set(
        vereditos.loc[vereditos["veredito"] == "parcial", "uf"].astype(str)
    )
    work = hotspots[hotspots["uf"].astype(str).isin(allowed)].copy()
    work["quality_flag"] = np.where(
        work["uf"].astype(str).isin(partial), "parcial", "ok"
    )
    # Mantém o metadado coerente com o que foi efetivamente exportado.
    total_accidents = int(work["n_acidentes"].sum()) if not work.empty else 0
    year_set: set[int] = set()
    if not work.empty and "por_ano" in work.columns:
        for value in work["por_ano"]:
            year_set.update(int(key) for key in value.keys())
    years = sorted(year_set)
    limitacoes = [
        "Fonte complementar: não cobre rodovias federais (PRF).",
        "Cobertura de coordenadas varia por UF; ver meta.quality_por_uf.",
        "Registros com tp_rodovia=FEDERAL foram excluídos para não duplicar a camada PRF.",
        "Níveis calculados por percentis apenas entre hotspots RENAEST.",
        "total_acidentes_considerados = sinistros dentro dos hotspots exportados.",
        "Sem dados pessoais: somente agregados por trecho.",
    ]
    document = build_document(
        work,
        vereditos,
        cuts=cuts,
        ufs=allowed,
        years=years,
        total_accidents=total_accidents,
        arquivo_origem=arquivo_origem,
        limitacoes=limitacoes,
    )
    return {"document": document, "output": write_document(document, out_path)}
