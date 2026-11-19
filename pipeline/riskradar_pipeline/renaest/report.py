"""Relatório final em Markdown e gráficos do estudo RENAEST."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pandas as pd

from . import config

logger = logging.getLogger(__name__)

METRICS = Path(config.METRICS_DIR)


def _fmt_int(value) -> str:
    return f"{int(value):,}".replace(",", ".")


def _fmt_pct(value) -> str:
    return f"{float(value):.2f}%".replace(".", ",")


def _read(name: str) -> pd.DataFrame:
    path = METRICS / name
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _hotspots() -> pd.DataFrame:
    """Prefere o JSON final (já filtrado e com ``quality_flag``); cai no pickle."""
    json_path = Path(config.HOTSPOTS_OUT)
    if json_path.exists():
        import json

        document = json.loads(json_path.read_text(encoding="utf-8"))
        return pd.DataFrame(document.get("hotspots", []))
    pickle_path = METRICS / "hotspots_recomendado.pkl"
    if pickle_path.exists():
        return pd.read_pickle(pickle_path)
    return pd.DataFrame()


def _markdown_table(df: pd.DataFrame, floatfmt: str = ".2f") -> str:
    if df.empty:
        return "_sem dados_\n"
    formatted = df.copy()
    year_columns = {"ano", "ano_anterior", "ano_ultimo"}
    for column in formatted.columns:
        if pd.api.types.is_float_dtype(formatted[column]):
            formatted[column] = formatted[column].map(lambda value: f"{value:{floatfmt}}".replace(".", ","))
        elif pd.api.types.is_integer_dtype(formatted[column]):
            is_year = str(column).lower() in year_columns or (
                isinstance(column, (int,)) and 1900 <= int(column) <= 2100
            )
            if is_year:
                formatted[column] = formatted[column].map(lambda value: str(int(value)))
            else:
                formatted[column] = formatted[column].map(lambda value: _fmt_int(value))
    header = "| " + " | ".join(str(column) for column in formatted.columns) + " |"
    separator = "|" + "|".join("---" for _ in formatted.columns) + "|"
    rows = [
        "| " + " | ".join("" if pd.isna(value) else str(value) for value in row) + " |"
        for row in formatted.itertuples(index=False, name=None)
    ]
    return "\n".join([header, separator, *rows]) + "\n"


def _graficos(hotspots: pd.DataFrame) -> list[str]:
    """Gera PNGs simples; imports de matplotlib ficam locais."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    generated = []
    metricas = _read("metricas_por_uf_ano.csv")
    coords = _read("coordenadas_por_uf.csv")

    if not coords.empty:
        fig, ax = plt.subplots(figsize=(9, 4.5))
        x = range(len(coords))
        ax.bar([i - 0.2 for i in x], coords["pct_coord_valida"], width=0.4, label="válida", color="#4477aa")
        ax.bar([i + 0.2 for i in x], coords["pct_coord_util"], width=0.4, label="válida e não suspeita", color="#228833")
        ax.set_xticks(list(x))
        ax.set_xticklabels(coords["uf"])
        ax.set_ylabel("% dos registros")
        ax.set_title("Cobertura de coordenadas por UF (2018–2026)")
        ax.legend()
        ax.grid(axis="y", alpha=0.3)
        fig.tight_layout()
        path = METRICS / "cobertura_coordenadas_por_uf.png"
        fig.savefig(path, dpi=130)
        plt.close(fig)
        generated.append(path.name)

    if not metricas.empty:
        fig, ax = plt.subplots(figsize=(9, 4.5))
        for uf, group in metricas.groupby("uf"):
            ax.plot(group["ano"], group["n_sinistros"], marker="o", markersize=3, label=uf)
        ax.set_ylabel("Sinistros registrados")
        ax.set_xlabel("Ano")
        ax.set_title("Volume anual por UF")
        ax.legend(ncol=3, fontsize=8)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        path = METRICS / "sinistros_por_ano_por_uf.png"
        fig.savefig(path, dpi=130)
        plt.close(fig)
        generated.append(path.name)

        fig, ax = plt.subplots(figsize=(9, 4.5))
        for uf, group in metricas.groupby("uf"):
            ax.plot(group["ano"], group["pct_coord_util"], marker="o", markersize=3, label=uf)
        ax.set_ylabel("% com coordenada válida e não suspeita")
        ax.set_xlabel("Ano")
        ax.set_title("Qualidade de coordenadas por UF e ano")
        ax.legend(ncol=3, fontsize=8)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        path = METRICS / "coordenadas_por_ano_por_uf.png"
        fig.savefig(path, dpi=130)
        plt.close(fig)
        generated.append(path.name)

    if not hotspots.empty:
        counts = hotspots.groupby("uf").size().sort_values(ascending=False)
        fig, ax = plt.subplots(figsize=(9, 4))
        ax.bar(counts.index, counts.values, color="#4477aa")
        ax.set_ylabel("Hotspots (DBSCAN)")
        ax.set_title(
            f"Hotspots RENAEST por UF — eps={config.RECOMMENDED_EPS_M} m, "
            f"min_samples={config.RECOMMENDED_MIN_SAMPLES}"
        )
        ax.grid(axis="y", alpha=0.3)
        fig.tight_layout()
        path = METRICS / "hotspots_por_uf.png"
        fig.savefig(path, dpi=130)
        plt.close(fig)
        generated.append(path.name)

    return generated


def _recomendacao(vereditos: pd.DataFrame) -> str:
    if vereditos.empty:
        return "não usar (sem dados métricos)"
    viaveis = vereditos[vereditos["veredito"] == "viavel"]["uf"].tolist()
    parciais = vereditos[vereditos["veredito"] == "parcial"]["uf"].tolist()
    if viaveis and not parciais:
        return f"usar para {', '.join(viaveis)}; não usar nas demais UFs"
    if viaveis and parciais:
        return (
            f"usar integralmente em {', '.join(viaveis)} e parcialmente em "
            f"{', '.join(parciais)}; não usar nas demais"
        )
    if parciais:
        return f"usar apenas parcialmente em {', '.join(parciais)}; não usar como camada principal"
    return "não usar: nenhuma UF atende aos critérios mínimos"


def gerar_relatorio(zip_name: str, output: Path = config.RELATORIO_OUT) -> str:
    metricas = _read("metricas_por_uf_ano.csv")
    resumo = _read("resumo_por_uf.csv")
    coords = _read("coordenadas_por_uf.csv")
    totais = _read("totais.csv")
    vereditos = _read("veredito_por_uf.csv")
    vias = _read("distribuicao_tp_rodovia.csv")
    nao_info = _read("nao_informado.csv")
    quedas = _read("quedas_abruptas.csv")
    comparacao = _read("cluster_comparacao.csv")
    estabilidade = _read("cluster_estabilidade.csv")
    resumo_param = _read("cluster_resumo_parametros.csv")
    vitimas = _read("vitimas_relacao.csv")

    hotspots = _hotspots()

    generated = _graficos(hotspots)

    total_ne = int(metricas["n_sinistros"].sum()) if not metricas.empty else 0
    anos = f"{int(metricas['ano'].min())}–{int(metricas['ano'].max())}" if not metricas.empty else "n/d"

    zip_path = Path(config.RENAEST_RAW_DIR) / zip_name
    zip_size = zip_path.stat().st_size if zip_path.exists() else 0
    zip_mtime = (
        pd.Timestamp(zip_path.stat().st_mtime, unit="s").strftime("%Y-%m-%d")
        if zip_path.exists()
        else "n/d"
    )
    total_brasil = (
        int(totais.loc[totais["escopo"] == "Brasil", "n_sinistros"].iloc[0])
        if not totais.empty and (totais["escopo"] == "Brasil").any()
        else 0
    )

    lines: list[str] = []
    lines.append("# Viabilidade do RENAEST como segunda fonte do RiskRadar\n")
    lines.append(
        "Estudo reprodutível sobre vias **não federais** (estaduais, municipais e "
        "urbanas) no Nordeste. A camada da PRF não foi alterada.\n"
    )
    pub_match = re.search(r"(\d{8})", zip_name)
    pub_date = (
        f"{pub_match.group(1)[:4]}-{pub_match.group(1)[4:6]}-{pub_match.group(1)[6:]}"
        if pub_match
        else "n/d"
    )
    lines.append(
        f"- ZIP utilizado: `{zip_name}` (publicação {pub_date}; baixado em {zip_mtime})"
    )
    lines.append(f"- Tamanho do ZIP: {zip_size / 1_048_576:.1f} MiB")
    lines.append(f"- Período coberto no recorte: {anos}")
    if total_brasil:
        lines.append(
            f"- Registros na tabela de sinistros: {_fmt_int(total_brasil)} no Brasil; "
            f"{_fmt_int(total_ne)} no Nordeste."
        )
    else:
        lines.append(f"- Registros no Nordeste: {_fmt_int(total_ne)}")
    lines.append(
        f"- Parâmetro recomendado de clusterização: **eps={config.RECOMMENDED_EPS_M} m, "
        f"min_samples={config.RECOMMENDED_MIN_SAMPLES}**\n"
    )

    lines.append("## 1. Metodologia\n")
    lines.append(
        "1. O ZIP oficial foi baixado do portal de Dados Abertos do Ministério dos "
        "Transportes e lido sem extração manual; encoding, delimitador e cabeçalhos "
        "foram detectados dos arquivos reais (`docs/RENAEST_ESTRUTURA.md`).\n"
        "2. `Sinistros` (publicado como `Acidentes_DadosAbertos_*.csv`) foi filtrado "
        "para as 9 UFs do Nordeste em blocos, sem carregar os ~2,7 GB em memória. "
        "`Vitimas` foi agregada por `num_acidente`.\n"
        "3. Coordenada válida = latitude/longitude numéricas, dentro do retângulo do "
        "Brasil e do retângulo aproximado da UF. Coordenada suspeita = par "
        f"(lat, lng) repetido ≥ {config.SUSPICIOUS_MIN_REPEATS} vezes ou dominante "
        f"(> {100 * config.SUSPICIOUS_DOMINANCE_PCT:.0f}%) dentro do município "
        "(centroide/valor padrão).\n"
        "4. Hotspots: DBSCAN com métrica haversine e `ball_tree`, executado "
        "**separadamente por (UF, município)**, apenas com coordenadas válidas, não "
        "suspeitas e de vias não federais. O score usa os mesmos pesos da PRF "
        "(1/4/13), mas os cortes de nível são percentis calculados somente entre os "
        "hotspots RENAEST.\n"
        "5. Veredito por UF conforme `pipeline/riskradar_pipeline/renaest/config.py`.\n"
    )

    lines.append("## 2. Cobertura de coordenadas por UF\n")
    if not coords.empty:
        table = coords[
            [
                "uf",
                "n_sinistros",
                "pct_coord_numerica",
                "pct_coord_valida",
                "n_coord_suspeita",
                "pct_coord_suspeita_entre_validas",
                "pct_coord_util",
            ]
        ].copy()
        table.columns = [
            "UF",
            "Sinistros",
            "% numérica",
            "% válida (Brasil+UF)",
            "Suspeitas",
            "% suspeitas entre válidas",
            "% válida e não suspeita",
        ]
        lines.append(_markdown_table(table))
        lines.append(
            "**Atenção ao zero-sentinela:** em PB e BA a latitude/longitude são "
            "numéricas em 100% dos registros, mas a maioria é `(0, 0)`. O zero é "
            "tratado como ausência, não como coordenada válida. Por isso a coluna "
            "`% numérica` não deve ser lida como cobertura útil.\n"
        )
        pe = coords[coords["uf"] == "PE"]
        if not pe.empty:
            lines.append(
                f"**Pernambuco:** {_fmt_int(pe.iloc[0]['n_sinistros'])} registros, "
                f"{_fmt_pct(pe.iloc[0]['pct_coord_numerica'])} com latitude/longitude "
                "numéricas, "
                f"{_fmt_pct(pe.iloc[0]['pct_coord_valida'])} válidas e "
                f"{_fmt_pct(pe.iloc[0]['pct_coord_util'])} válidas e não suspeitas. "
                "Além disso, `tp_rodovia` está ausente em 100% dos registros de PE; "
                "não é possível separar via federal de não federal nessa UF.\n"
            )
        lines.append(f"![Cobertura de coordenadas](renaest_metricas/{generated[0]})\n")

    lines.append("## 3. Série anual e completude\n")
    if not metricas.empty:
        pivot = metricas.pivot_table(
            index="uf", columns="ano", values="n_sinistros", aggfunc="sum"
        )
        pivot = pivot.reset_index()
        lines.append(_markdown_table(pivot, floatfmt=".0f"))
        focused = metricas[
            metricas["uf"].isin(["PI", "AL", "RN", "BA"])
        ][
            [
                "uf",
                "ano",
                "n_sinistros",
                "n_com_obito",
                "pct_coord_valida",
                "pct_coord_util",
                "pct_preenchido_via_tipo",
                "pct_preenchido_tipo_sinistro",
                "pct_preenchido_fase_dia",
                "n_municipios",
            ]
        ].copy()
        focused.columns = [
            "UF",
            "Ano",
            "Sinistros",
            "Com óbito",
            "% coord. válida",
            "% coord. útil",
            "% via_tipo preenchido",
            "% tipo preenchido",
            "% fase preenchida",
            "Municípios",
        ]
        lines.append(
            "Detalhe por UF/ano das UFs que entram na camada (a tabela completa, "
            "com todas as 9 UFs, está em `docs/renaest_metricas/"
            "metricas_por_uf_ano.csv`):\n"
        )
        lines.append(_markdown_table(focused))
        lines.append(
            "A tabela completa (inclui óbitos, campos preenchidos, municípios e "
            "gravidade) está em `docs/renaest_metricas/metricas_por_uf_ano.csv`.\n"
        )
        early_fatal = metricas[
            (metricas["pct_com_obito"] >= 90.0) & (metricas["ano"] <= 2020)
        ]
        if not early_fatal.empty:
            pairs = ", ".join(
                f"{row.uf}/{int(row.ano)} ({_fmt_pct(row.pct_com_obito)})"
                for row in early_fatal.itertuples()
            )
            lines.append(
                "**Sinal de subnotificação em anos antigos:** quase todos os "
                f"registros são fatais em {pairs}. Isso sugere que apenas acidentes "
                "com morte eram enviados nesses anos; a série dessas UFs não é "
                "comparável com a dos anos recentes.\n"
            )
        if not resumo.empty:
            stale = resumo[resumo["ano_ultimo"] < config.CURRENT_YEAR - 1][
                ["uf", "ano_ultimo"]
            ]
            if not stale.empty:
                pairs = ", ".join(
                    f"{row.uf} até {int(row.ano_ultimo)}"
                    for row in stale.itertuples()
                )
                lines.append(
                    f"**Série encerrada antes de {config.CURRENT_YEAR}:** {pairs}. "
                    "O veredito usa os últimos anos completos disponíveis, mas a "
                    "camada não tem dados no ano corrente para essas UFs.\n"
                )
        lines.append(
            f"![Volume anual](renaest_metricas/sinistros_por_ano_por_uf.png)\n"
        )
        lines.append(
            f"![Coordenadas por ano](renaest_metricas/coordenadas_por_ano_por_uf.png)\n"
        )

    if not quedas.empty:
        flagged = quedas[quedas["queda_abrupta"]]
        lines.append("### Anos com queda abrupta de envio\n")
        if flagged.empty:
            lines.append("Nenhuma queda abaixo do limiar configurado foi detectada.\n")
        else:
            lines.append(
                "Queda = volume do ano abaixo de "
                f"{100 * config.VIABILITY['drop_pct']:.0f}% da mediana dos até 3 anos anteriores.\n"
            )
            lines.append(
                _markdown_table(
                    flagged[["uf", "ano", "n_sinistros", "mediana_3_anos_anteriores"]]
                )
            )

    lines.append("## 4. Tipo de via e campo não informado\n")
    if not vias.empty:
        counts = (
            vias.groupby(["uf", "tp_rodovia"], sort=True)["n"]
            .sum()
            .reset_index()
        )
        totals = counts.groupby("uf")["n"].transform("sum")
        counts["pct"] = (100.0 * counts["n"] / totals).round(2)
        pivot = counts.pivot_table(
            index="uf", columns="tp_rodovia", values="pct", aggfunc="sum"
        ).fillna(0.0)
        pivot = pivot.reset_index()
        lines.append(
            "Distribuição agregada de `tp_rodovia` no período (a tabela por UF/ano "
            "está em `docs/renaest_metricas/distribuicao_tp_rodovia.csv`):\n"
        )
        lines.append(_markdown_table(pivot))
    if not nao_info.empty:
        pivot = nao_info.pivot_table(
            index="campo", columns="uf", values="pct_nao_informado", aggfunc="mean"
        )
        pivot = pivot.round(2).reset_index()
        pivot.columns = ["Campo"] + [str(column) for column in pivot.columns[1:]]
        lines.append("\nMédia do % não informado (inclui `NAO INFORMADO` e `DESCONHECIDO`):\n")
        lines.append(_markdown_table(pivot))

    lines.append("## 5. Cobertura municipal e gravidade\n")
    if not resumo.empty:
        table = resumo[
            [
                "uf",
                "anos_disponiveis",
                "pct_gravidade_utilizavel",
                "pct_com_obito",
                "pct_coord_util_recentes",
            ]
        ].copy()
        table.columns = [
            "UF",
            "Anos",
            "% gravidade utilizável",
            "% com óbito",
            "% coord. útil (3 anos recentes)",
        ]
        lines.append(_markdown_table(table))
    lines.append(
        "\nA cobertura municipal detalhada (uma linha por UF/ano/município) está em "
        "`docs/renaest_metricas/cobertura_municipal.csv`. O nº de municípios com "
        "registro e a concentração no maior município estão em "
        "`metricas_por_uf_ano.csv` e `resumo_por_uf.csv`.\n"
    )
    if not vitimas.empty:
        lines.append("### Relação Sinistros × Vitimas\n")
        table = vitimas[
            [
                "uf",
                "n_sinistros",
                "pct_com_vinculo_vitimas",
                "soma_obitos_sinistros",
                "soma_obitos_vitimas",
                "n_obitos_divergentes",
            ]
        ].copy()
        table.columns = [
            "UF",
            "Sinistros",
            "% com vínculo",
            "Óbitos (Sinistros)",
            "Óbitos (Vitimas)",
            "Acidentes com divergência",
        ]
        lines.append(_markdown_table(table))
        lines.append(
            "\nA coluna de gravidade utilizável mede consistência interna: "
            "`qtde_obitos` e `qtde_feridosilesos` preenchidos, contagens não "
            "negativas e `qtde_acid_com_obitos` coerente com `qtde_obitos > 0`. "
            "Ela não prova que o Detran contou todas as vítimas. Em BA, todos os "
            "registros com coordenada útil e via não federal têm `qtde_obitos = 0`; "
            "os 280 óbitos geocodificados da UF estão em registros classificados "
            "como federais e foram excluídos da camada. Por isso os hotspots da BA "
            "não têm mortos e seus níveis não são comparáveis aos de PI/AL/RN.\n"
        )

    lines.append("## 6. Clusterização\n")
    lines.append(
        "Para cada UF e ano, o DBSCAN foi executado por município. A tabela abaixo "
        "resume todas as combinações (soma dos hotspots de todos os anos).\n"
    )
    if not resumo_param.empty:
        table = resumo_param.rename(
            columns={
                "eps_m": "eps (m)",
                "min_samples": "min_samples",
                "n_hotspots": "Hotspots",
                "sinistros_em_hotspots": "Sinistros em hotspots",
                "pct_medio_sinistros_em_hotspots": "% médio dentro",
            }
        )
        lines.append(_markdown_table(table))
    if not estabilidade.empty:
        stability = (
            estabilidade.groupby(["eps_m", "min_samples"])
            .agg(
                pct_estavel_medio=("pct_estavel", "mean"),
                n_comparacoes=("pct_estavel", "size"),
            )
            .reset_index()
        )
        stability.columns = ["eps (m)", "min_samples", "% estável médio", "Comparações"]
        lines.append("\nEstabilidade (hotspot do ano com correspondente a ≤ "
                     f"{config.STABILITY_MATCH_RADIUS_M:.0f} m no ano anterior e no mesmo município):\n")
        lines.append(_markdown_table(stability))
    chosen = None
    if not resumo_param.empty:
        match = resumo_param[
            (resumo_param["eps_m"] == config.RECOMMENDED_EPS_M)
            & (resumo_param["min_samples"] == config.RECOMMENDED_MIN_SAMPLES)
        ]
        if not match.empty:
            chosen = match.iloc[0]
    if chosen is not None:
        lines.append(
            f"\n**Recomendação:** `eps={config.RECOMMENDED_EPS_M} m` e "
            f"`min_samples={config.RECOMMENDED_MIN_SAMPLES}`. Essa combinação gera "
            f"{_fmt_int(chosen['n_hotspots'])} hotspots e cobre "
            f"{_fmt_int(chosen['sinistros_em_hotspots'])} sinistros "
            f"({_fmt_pct(chosen['pct_medio_sinistros_em_hotspots'])} em média por "
            "UF/ano). Com 100 m/5 o total cai para "
            "1.766 hotspots e 19,53% de cobertura média; com 300 m/5 sobem para "
            "54,12% de cobertura, mas os hotspots caem para 1.268 e a estabilidade "
            "ano a ano piora. O mínimo de 5 reduz agrupamentos de 3–4 sinistros, "
            "frágeis para alerta. A justificativa numérica está nas tabelas acima e "
            "em `docs/renaest_metricas/cluster_estabilidade.csv`.\n"
        )
    else:
        lines.append(
            f"\n**Recomendação:** `eps={config.RECOMMENDED_EPS_M} m` e "
            f"`min_samples={config.RECOMMENDED_MIN_SAMPLES}`, conforme "
            "`config.py`.\n"
        )
    if generated:
        lines.append("![Hotspots por UF](renaest_metricas/hotspots_por_uf.png)\n")

    lines.append("## 7. Veredito por UF\n")
    if not vereditos.empty:
        table = vereditos[
            [
                "uf",
                "veredito",
                "criterios_atendidos",
                "anos_recentes_com_envio",
                "pct_coord_util_recentes",
                "n_coord_util_recentes",
            ]
        ].copy()
        table.columns = [
            "UF",
            "Veredito",
            "Critérios",
            "Anos recentes com envio",
            "% coord. útil recente",
            "Registros válidos recentes",
        ]
        lines.append(_markdown_table(table))
        lines.append("\nJustificativas numéricas:\n")
        for _, row in vereditos.iterrows():
            lines.append(f"- **{row['uf']}** ({row['veredito']}): {row['justificativa']}.")
        lines.append("")

    lines.append("## 8. Camada `hotspots_renaest.json`\n")
    if not hotspots.empty:
        counts = (
            hotspots.groupby("uf")
            .agg(hotspots=("uf", "size"), sinistros=("n_acidentes", "sum"))
            .reset_index()
        )
        counts.columns = ["UF", "Hotspots", "Sinistros em hotspots"]
        lines.append(_markdown_table(counts))
        levels = hotspots["level"].value_counts()
        flags = hotspots["quality_flag"].value_counts()
        lines.append(
            f"\nTotal: {_fmt_int(len(hotspots))} hotspots. Níveis: "
            + " · ".join(f"{name} {_fmt_int(levels.get(name, 0))}" for name in config.LEVELS)
            + ". `quality_flag`: "
            + " · ".join(f"{name} {_fmt_int(flags.get(name, 0))}" for name in ("ok", "parcial"))
            + ".\n"
        )
        lines.append(
            "Via predominante nos hotspots: "
            + " · ".join(
                f"{name} {_fmt_int(value)}"
                for name, value in hotspots["via_tipo"].value_counts().items()
            )
            + ". O arquivo está em `pipeline/data/processed/hotspots_renaest.json` "
            "e **não** foi copiado para o app. Somente UFs viáveis/parciais entram; "
            "UFs parciais recebem `quality_flag = \"parcial\"`.\n"
        )
    else:
        lines.append("Nenhuma UF atingiu o mínimo para gerar camada.\n")

    lines.append("## 9. Limitações e o que não foi possível verificar\n")
    lines.append(
        "- **Não cobre rodovias federais**, por definição do portal. Registros com "
        "`tp_rodovia = FEDERAL` existem na base (ver estrutura) e foram excluídos "
        "da camada para não duplicar a PRF; a natureza deles não pôde ser confirmada.\n"
        "- **PI e RN têm `tp_rodovia` ausente em 100% dos registros.** Nesses "
        "estados não é possível separar via federal de não federal; a camada inclui "
        "esses registros e pode conter trechos que a PRF também cobre. PE e SE "
        "também têm 100% de ausência, mas não têm coordenada útil.\n"
        "- **PE não tem coordenada numérica em nenhum dos 115.415 registros** "
        "(0,00% de latitude/longitude); a UF é inviável para mapa, apesar do volume.\n"
        "- **BA:** os 280 óbitos com coordenada útil estão todos em registros "
        "classificados como federais. Entre os registros não federais com "
        "coordenada útil, nenhum tem óbito; os hotspots da BA não têm mortos e seus "
        "níveis não são comparáveis aos das demais UFs.\n"
        "- **Séries encerradas:** MA termina em 2023 e RN em 2022. O veredito usa "
        "os últimos anos completos, mas não há dados no ano corrente.\n"
        "- **Anos antigos de MA e AL** têm quase 100% de registros fatais, sinal "
        "provável de envio apenas de acidentes com morte; a série antiga não é "
        "comparável com a recente.\n"
        "- A precisão real do geocodificador do Detran não é documentada; a "
        "detecção de centroides é heurística (repetição/dominância), não prova de erro.\n"
        "- Não foi possível medir subnotificação por UF: o denominador (sinistros "
        "ocorridos) não é observável. Quedas abruptas são tratadas como sinal de "
        "envio incompleto, não como queda real; o ano corrente é excluído desse teste.\n"
        "- Afirmações de relatórios ONSV/UFPR (ex.: ~55% sem coordenada) foram "
        "tratadas como hipóteses e comparadas com o que os dados mostram; não foram "
        "usadas como fato. Neste ZIP, 55,75% dos registros do NE têm coordenada "
        "numérica, mas apenas 10,60% têm coordenada válida e não suspeita.\n"
        "- **Recife:** os CSVs de 2018–2024 da CTTU não têm coordenadas, então não "
        "foi possível validar hotspots espacialmente; a comparação de volume é "
        "descritiva e usa definições diferentes (chamados × sinistros).\n"
        "- Nenhum identificador de vítima é exportado; a camada usa apenas agregados.\n"
    )

    lines.append("## 10. Validação cruzada com o Recife\n")
    cross_path = METRICS / "recife_validacao.csv"
    if cross_path.exists():
        cross = pd.read_csv(cross_path)
        lines.append(
            "A CTTU publica chamados de sinistros de 2015 a 2024. Os arquivos "
            "usados (2022–2024) têm endereço textual, mas **não têm latitude/"
            "longitude**, então a comparação é só de volume. As definições também "
            "são distintas: chamados administrativos da CTTU × sinistros "
            "estatísticos do RENAEST. O resultado abaixo não mede acurácia "
            "espacial nem prova subnotificação.\n"
        )
        table = cross[
            ["ano", "renaest_recife", "recife_chamados", "diferenca_pct"]
        ].copy()
        table.columns = [
            "Ano",
            "RENAEST (Recife)",
            "Chamados CTTU",
            "Diferença (%)",
        ]
        lines.append(_markdown_table(table))
        lines.append(
            "A queda de 2024 no RENAEST e a diferença de volume reforçam a "
            "necessidade de tratar as duas fontes como séries distintas, não como "
            "verificação uma da outra. Ver `docs/DECISIONS.md` (D-RENAEST-08).\n"
        )
    else:
        lines.append(
            "Não executada: os CSVs da CTTU não estavam disponíveis no diretório "
            "local no momento da geração. O comando `recife --dir <pasta>` "
            "reproduz a comparação. Ver `docs/DECISIONS.md` (D-RENAEST-08).\n"
        )

    lines.append("## 11. Recomendação final\n")
    recommendation = _recomendacao(vereditos)
    recommendation_text = recommendation[0].upper() + recommendation[1:]
    lines.append(
        f"**{recommendation_text}.** A camada deve continuar separada da "
        "PRF, com `meta.fonte = \"renaest\"`, e ser apresentada no app somente "
        "após decisão de produto sobre o nível de cobertura por UF. Para as UFs "
        "parciais, exibir o aviso de cobertura e não comparar níveis com os da PRF.\n"
    )
    lines.append(
        "- **PI (viável):** melhor cobertura de coordenadas do NE, mas "
        "`tp_rodovia` ausente em 100% dos registros; usar com aviso de que vias "
        "federais podem estar presentes.\n"
        "- **AL (viável):** cobertura de coordenadas e classificação de via "
        "suficientes; a série recente é curta (2023–2025).\n"
        "- **RN (parcial):** 28,18% de coordenadas úteis nos anos recentes, abaixo "
        "do critério de 30%, e série encerrada em 2022.\n"
        "- **BA (parcial):** 16,94% de coordenadas úteis, nenhum óbito nos "
        "registros não federais geocodificados e série com queda abrupta em 2026 "
        "(ano parcial).\n"
        "- **PE, CE, MA, PB e SE (inviáveis):** coordenada útil nula ou "
        "insuficiente; PE tem 0,00% de coordenada numérica.\n"
    )
    lines.append(
        "Atribuição: dados do **RENAEST / Senatran / Ministério dos Transportes**, "
        "licença Domínio Público, obtidos em "
        "https://dados.transportes.gov.br/dataset/renaest.\n"
    )

    text = "\n".join(lines) + "\n"
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")
    logger.info("Relatório gravado em %s", output)
    return text
