"""Geração de ``docs/RENAEST_ESTRUTURA.md`` a partir dos arquivos reais.

Nada aqui usa nomes de coluna presumidos: o cabeçalho e os tipos são lidos do
ZIP e os valores distintos saem dos caches preparados (Nordeste completo).
"""

from __future__ import annotations

import logging
import zipfile
from collections import Counter
from pathlib import Path

import pandas as pd

from . import config
from .analysis import carregar_preparado
from .load import detect_delimiter, detect_encoding_bytes, inventory_zip

logger = logging.getLogger(__name__)

CATEGORICAL_FIELDS = [
    "tp_rodovia",
    "via_tipo",
    "tipo_sinistro",
    "fase_dia",
    "cond_pista",
    "tp_pista",
    "cond_meteorologica",
]


def _sample_member(zip_path: Path, member: str, nrows: int = 200_000) -> pd.DataFrame:
    with zipfile.ZipFile(zip_path) as archive:
        with archive.open(member) as handle:
            return pd.read_csv(
                handle,
                sep=";",
                encoding="utf-8-sig",
                dtype=str,
                keep_default_na=False,
                na_values=[],
                nrows=nrows,
                engine="c",
            )


def _infer_type(series: pd.Series) -> str:
    sample = series.dropna().astype(str).str.strip()
    sample = sample[sample != ""].head(5000)
    if sample.empty:
        return "vazio"
    numeric = pd.to_numeric(sample.str.replace(",", ".", regex=False), errors="coerce")
    if numeric.notna().mean() > 0.95:
        return "numérico"
    dates = pd.to_datetime(sample, errors="coerce", format="mixed")
    if dates.notna().mean() > 0.95:
        return "data"
    if sample.nunique() <= 30:
        return "categórico"
    return "texto"


def _distinct(df: pd.DataFrame, column: str) -> pd.DataFrame:
    values = df[column].astype(str).str.strip().replace({"nan": ""})
    values = values.where(values.ne(""), "(vazio)")
    counts = values.value_counts().rename("n").reset_index()
    counts.columns = ["valor", "n"]
    counts["pct"] = (100.0 * counts["n"] / len(df)).round(2)
    return counts


def gerar_totais(
    zip_path: Path,
    output: Path | None = config.METRICS_DIR / "totais.csv",
    inventory=None,
) -> dict:
    """Conta registros no Brasil e no Nordeste e grava ``totais.csv``."""
    inventory = inventory or inventory_zip(zip_path)
    counts = contar_registros(zip_path, inventory.tables["sinistros"])
    rows = [
        {"escopo": "Brasil", "uf": "", "n_sinistros": counts["total_brasil"]},
        {"escopo": "Nordeste", "uf": "", "n_sinistros": counts["total_nordeste"]},
    ]
    for uf in config.NORTHEAST_UFS:
        rows.append(
            {"escopo": "UF", "uf": uf, "n_sinistros": int(counts["por_uf"].get(uf, 0))}
        )
    frame = pd.DataFrame(rows)
    if output is not None:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(output, index=False)
    logger.info(
        "Totais: %d no Brasil, %d no Nordeste",
        counts["total_brasil"],
        counts["total_nordeste"],
    )
    return counts


def gerar_estrutura(
    zip_path: Path,
    output: Path = config.ESTRUTURA_OUT,
) -> str:
    inventory = inventory_zip(zip_path)
    totals = gerar_totais(zip_path, inventory=inventory)
    lines: list[str] = []
    lines.append("# Estrutura real dos arquivos do RENAEST\n")
    lines.append(
        "Gerado automaticamente por `pipeline/riskradar_pipeline/renaest/inspect.py` "
        "a partir do ZIP oficial. Nenhum nome de coluna foi presumido.\n"
    )
    lines.append(f"- Arquivo: `{zip_path.name}`")
    lines.append(f"- Tamanho do ZIP: {zip_path.stat().st_size / 1_048_576:.1f} MiB\n")

    lines.append("## 1. Membros do ZIP\n")
    lines.append("| Membro | Tabela | Bytes descomprimidos | Bytes comprimidos |")
    lines.append("|---|---|---:|---:|")
    for member in inventory.members:
        lines.append(
            f"| `{member['name']}` | {member['table'] or 'desconhecida'} | "
            f"{member['size_bytes']:,} | {member['compressed_bytes']:,} |".replace(",", ".")
        )
    total_brasil = f"{totals['total_brasil']:,}".replace(",", ".")
    total_ne = f"{totals['total_nordeste']:,}".replace(",", ".")
    pct_ne = 100.0 * totals["total_nordeste"] / max(totals["total_brasil"], 1)
    lines.append(
        f"\nRegistros na tabela de sinistros: **{total_brasil}** no Brasil, "
        f"**{total_ne}** no Nordeste ({pct_ne:.2f}% do total). "
        "Detalhe por UF em `docs/renaest_metricas/totais.csv`."
    )

    lines.append("\n## 2. Codificação, delimitador e colunas\n")
    headers: dict[str, list[str]] = {}
    samples: dict[str, pd.DataFrame] = {}
    for member in inventory.members:
        if not member["table"]:
            continue
        with zipfile.ZipFile(zip_path) as archive:
            with archive.open(member["name"]) as handle:
                head = handle.read(262_144)
        encoding = detect_encoding_bytes(head)
        sample_text = head.decode(encoding, errors="replace")
        delimiter = detect_delimiter(sample_text)
        sample = _sample_member(zip_path, member["name"])
        headers[member["table"]] = list(sample.columns)
        samples[member["table"]] = sample
        lines.append(
            f"### `{member['name']}` ({member['table']})\n"
            f"- Encoding: `{encoding}`; delimitador: `{delimiter!r}`; "
            f"linhas na amostra: {len(sample):,}.".replace(",", ".")
        )
        lines.append("\n| # | Coluna | Tipo inferido |")
        lines.append("|---:|---|---|")
        for index, column in enumerate(sample.columns, start=1):
            lines.append(f"| {index} | `{column}` | {_infer_type(sample[column])} |")
        lines.append("")

    lines.append("## 3. Valores distintos das colunas categóricas (Nordeste completo)\n")
    frames = []
    for uf in config.NORTHEAST_UFS:
        try:
            frames.append(carregar_preparado(uf))
        except FileNotFoundError:
            continue
    if frames:
        df = pd.concat(frames, ignore_index=True)
        for column in CATEGORICAL_FIELDS:
            if column not in df.columns:
                continue
            table = _distinct(df, column)
            lines.append(f"### `{column}`\n")
            lines.append("| Valor | Registros | % |")
            lines.append("|---|---:|---:|")
            for _, row in table.iterrows():
                lines.append(f"| `{row['valor']}` | {int(row['n']):,} | {row['pct']:.2f}% |".replace(",", "."))
            lines.append("")
            if column == "tp_rodovia" and "sinistros" in samples:
                raw_sample = samples["sinistros"]
                if "tp_rodovia" in raw_sample.columns:
                    raw = (
                        raw_sample["tp_rodovia"]
                        .astype(str)
                        .str.strip()
                        .replace({"nan": "(vazio)"})
                    )
                    raw = raw.where(raw.ne(""), "(vazio)")
                    raw_counts = raw.value_counts(dropna=False).rename("n").reset_index()
                    raw_counts.columns = ["valor_bruto", "n"]
                    raw_counts["pct"] = (100.0 * raw_counts["n"] / len(raw_sample)).round(2)
                    sample_size = f"{len(raw_sample):,}".replace(",", ".")
                    lines.append(
                        "Valores **brutos** de `tp_rodovia` na amostra do CSV "
                        f"(primeiras {sample_size} linhas, antes da normalização):\n"
                    )
                    lines.append("| Valor bruto | Registros na amostra | % |")
                    lines.append("|---|---:|---:|")
                    for _, row in raw_counts.iterrows():
                        lines.append(
                            f"| `{row['valor_bruto']}` | {int(row['n']):,} | {row['pct']:.2f}% |".replace(",", ".")
                        )
                    lines.append("")

        lines.append("## 4. ``km_via`` — utilidade do campo\n")
        km = df["km_via"]
        nonzero = km.fillna(0) > 0
        lines.append(
            f"- Registros no NE: {len(df):,}; com `km_via > 0`: {int(nonzero.sum()):,} "
            f"({100.0 * nonzero.mean():.2f}%).".replace(",", ".")
        )
        lines.append(
            f"- Mediana entre os não zeros: {km[nonzero].median():.1f}; "
            f"percentil 99: {km[nonzero].quantile(0.99):.1f}; máximo: {km.max():.1f}."
        )
        por_via = (
            df.assign(tem_km=nonzero)
            .groupby("via_tipo", observed=True)["tem_km"]
            .agg(n="size", com_km="sum")
            .reset_index()
        )
        por_via["pct_com_km"] = (100.0 * por_via["com_km"] / por_via["n"]).round(2)
        lines.append("\n| via_tipo | Registros | com km > 0 | % |")
        lines.append("|---|---:|---:|---:|")
        for _, row in por_via.iterrows():
            lines.append(
                f"| `{row['via_tipo']}` | {int(row['n']):,} | {int(row['com_km']):,} | {row['pct_com_km']:.2f}% |".replace(",", ".")
            )

        lines.append("\n## 5. Registros que parecem rodovia federal\n")
        federal = df[df["tp_rodovia"].astype(str).str.upper().eq("FEDERAL")]
        lines.append(
            f"- Total com `tp_rodovia = FEDERAL`: {len(federal):,} "
            f"({100.0 * len(federal) / max(len(df), 1):.2f}% do NE).".replace(",", ".")
        )
        if not federal.empty:
            table = (
                federal.groupby(["uf", "ano"]).size().rename("n").reset_index()
            )
            lines.append("\n| UF | Ano | Registros FEDERAL |")
            lines.append("|---|---:|---:|")
            for _, row in table.iterrows():
                lines.append(f"| {row['uf']} | {int(row['ano'])} | {int(row['n']):,} |".replace(",", "."))

        lines.append("\n## 6. Relação entre Sinistros e Vitimas\n")
        lines.append(
            "A chave testada foi `num_acidente` (presente nas duas tabelas). "
            "Em `Sinistros` ela é única (1 linha por acidente); em `Vitimas` há "
            "uma linha por pessoa envolvida. Os totais agregados são comparados "
            "em `docs/renaest_metricas/vitimas_relacao.csv`.\n"
        )
        if "num_acidente" in df.columns:
            duplicated = int(df["num_acidente"].duplicated().sum())
            lines.append(
                f"- Duplicatas de `num_acidente` nos acidentes do NE: {duplicated:,}."
                .replace(",", ".")
            )
        lines.append(
            "- Sem PII: a camada final não exporta `num_acidente`, `faixa_idade`, "
            "`genero` nem qualquer identificador de vítima."
        )
    else:
        lines.append(
            "Caches preparados não encontrados; rode `python -m riskradar_pipeline.renaest.cli cache` primeiro."
        )

    text = "\n".join(lines) + "\n"
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")
    logger.info("Estrutura gravada em %s", output)
    return text


def contar_registros(zip_path: Path, member: str) -> dict:
    """Conta linhas totais e do Nordeste (uma coluna, leitura em blocos)."""
    from .prepare import iter_chunks

    total = 0
    ne = 0
    ufs: dict[str, int] = {}
    for chunk in iter_chunks(zip_path, member, chunksize=1_000_000, usecols=["uf_acidente"]):
        total += len(chunk)
        valores = chunk["uf_acidente"].astype(str).str.strip().str.upper()
        ne += int(valores.isin(config.NORTHEAST_UFS).sum())
        for uf, n in valores.value_counts().items():
            ufs[uf] = ufs.get(uf, 0) + int(n)
    return {"total_brasil": total, "total_nordeste": ne, "por_uf": ufs}


def contagem_tipo_veiculo(zip_path: Path, member: str, sample_rows: int = 1_000_000) -> pd.DataFrame:
    """Top tipos de veículo (amostra), útil para documentar a tabela não usada."""
    sample = _sample_member(zip_path, member, nrows=sample_rows)
    counts = sample["tipo_veiculo"].value_counts().head(20).rename("n").reset_index()
    counts.columns = ["tipo_veiculo", "n"]
    return counts
