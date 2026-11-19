"""Carga e inspeção das tabelas do ZIP do RENAEST.

O ZIP mensal é cumulativo: contém ``Sinistros``, ``Localidade``,
``TipoVeiculo`` e ``Vitimas``. Nada aqui assume nomes de colunas: a função de
normalização só ajusta caixa/acento/espaços, e a inspeção imprime o cabeçalho
real antes de qualquer transformação.
"""

from __future__ import annotations

import csv
import logging
import re
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import pandas as pd

from . import config

logger = logging.getLogger(__name__)


def normalize_column(name: str) -> str:
    """Minúsculas, sem acento, ``snake_case`` (não renomeia semanticamente)."""
    text = str(name).replace("\ufeff", "").strip().strip('"').strip("'")
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza os nomes, sufixando duplicatas em vez de sobrescrevê-las."""
    seen: dict[str, int] = {}
    columns: list[str] = []
    for column in df.columns:
        normalized = normalize_column(column)
        if normalized in seen:
            seen[normalized] += 1
            normalized = f"{normalized}_{seen[normalized]}"
        else:
            seen[normalized] = 0
        columns.append(normalized)
    work = df.copy()
    work.columns = columns
    return work


def find_zip(raw_dir: str | Path = config.RENAEST_RAW_DIR) -> Path:
    """Retorna o ZIP mais recente disponível em ``raw_dir``."""
    directory = Path(raw_dir)
    candidates = sorted(directory.glob(config.RENAEST_ZIP_GLOB))
    if not candidates:
        raise FileNotFoundError(
            f"Nenhum ZIP do RENAEST encontrado em {directory.resolve()}. "
            "Baixe em https://dados.transportes.gov.br/dataset/renaest e "
            f"salve como {config.RENAEST_ZIP_GLOB.replace('*', 'AAAAAMMDD')}."
        )
    # O nome termina com a data de publicação (YYYYMMDD); usa também mtime como
    # desempate para arquivos renomeados.
    return max(candidates, key=lambda path: (path.stem[-8:], path.stat().st_mtime))


def table_key(member_name: str) -> str | None:
    """Mapeia o nome do membro do ZIP para a tabela lógica."""
    normalized = normalize_column(Path(member_name).stem)
    for alias, key in config.TABLE_ALIASES.items():
        if normalized == alias or normalized.startswith(alias):
            return key
    return None


@dataclass
class ZipInventory:
    path: Path
    members: list[dict] = field(default_factory=list)

    @property
    def tables(self) -> dict[str, str]:
        return {
            member["table"]: member["name"]
            for member in self.members
            if member.get("table")
        }


def inventory_zip(path: str | Path) -> ZipInventory:
    """Lista membros, tamanhos e a tabela lógica de cada um."""
    zip_path = Path(path)
    inventory = ZipInventory(path=zip_path)
    with zipfile.ZipFile(zip_path) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            inventory.members.append(
                {
                    "name": info.filename,
                    "size_bytes": info.file_size,
                    "compressed_bytes": info.compress_size,
                    "table": table_key(info.filename),
                }
            )
    return inventory


def detect_encoding_bytes(sample: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8"):
        try:
            sample.decode(encoding)
            return encoding
        except UnicodeDecodeError:
            continue
    return "latin-1"


def detect_delimiter(sample: str) -> str:
    first_line = sample.splitlines()[0] if sample.splitlines() else ""
    try:
        dialect = csv.Sniffer().sniff(first_line, delimiters=";,\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ";" if first_line.count(";") >= first_line.count(",") else ","
    # Vírgula decimal pode enganar o Sniffer; o cabeçalho manda.
    if first_line.count(";") > first_line.count(","):
        return ";"
    if first_line.count("\t") > max(first_line.count(";"), first_line.count(",")):
        return "\t"
    if first_line.count("|") > max(first_line.count(";"), first_line.count(",")):
        return "|"
    return delimiter


def read_table(zip_path: str | Path, member_name: str, nrows: int | None = None) -> pd.DataFrame:
    """Lê um membro do ZIP detectando encoding e delimitador reais."""
    with zipfile.ZipFile(zip_path) as archive:
        raw = archive.read(member_name)
    sample = raw[:262_144]
    encoding = detect_encoding_bytes(sample)
    sample_text = sample.decode(encoding, errors="replace")
    delimiter = detect_delimiter(sample_text)
    import io

    df = pd.read_csv(
        io.BytesIO(raw),
        sep=delimiter,
        encoding=encoding,
        dtype=str,
        keep_default_na=False,
        na_values=[],
        nrows=nrows,
        engine="python",
        on_bad_lines="warn",
    )
    df = normalize_columns(df)
    logger.info(
        "Lido %s: %d linhas, %d colunas (encoding=%s, sep=%r)",
        member_name,
        len(df),
        len(df.columns),
        encoding,
        delimiter,
    )
    return df


def load_tables(
    zip_path: str | Path | None = None,
    raw_dir: str | Path = config.RENAEST_RAW_DIR,
    nrows: int | None = None,
) -> tuple[dict[str, pd.DataFrame], ZipInventory]:
    """Carrega as quatro tabelas do ZIP mais recente."""
    zip_path = Path(zip_path) if zip_path else find_zip(raw_dir)
    inventory = inventory_zip(zip_path)
    tables: dict[str, pd.DataFrame] = {}
    for member in inventory.members:
        key = member.get("table")
        if key is None:
            logger.warning("Membro ignorado (tabela desconhecida): %s", member["name"])
            continue
        tables[key] = read_table(zip_path, member["name"], nrows=nrows)
    missing = set(config.TABLE_ALIASES.values()) - set(tables)
    if missing:
        raise ValueError(f"Tabelas ausentes no ZIP: {sorted(missing)}")
    return tables, inventory


def date_columns(df: pd.DataFrame) -> list[str]:
    """Colunas cujo nome sugere data (para descobrir o ano sem chutar índice)."""
    return [column for column in df.columns if "data" in column]


def add_year(df: pd.DataFrame) -> pd.DataFrame:
    """Adiciona ``ano`` a partir da primeira coluna de data parseável."""
    work = df.copy()
    for column in date_columns(work):
        # ISO (AAAA-MM-DD) e formatos brasileiros (DD/MM/AAAA) coexistem em
        # publicações distintas; tenta ISO primeiro e depois dia-primeiro.
        parsed = pd.to_datetime(work[column], errors="coerce", dayfirst=False)
        if parsed.notna().mean() < 0.9:
            parsed = pd.to_datetime(work[column], errors="coerce", dayfirst=True)
        if parsed.notna().mean() >= 0.9:
            work["ano"] = parsed.dt.year
            return work
    raise ValueError(
        "Não foi possível derivar o ano: nenhuma coluna de data com >= 90% de "
        f"valores parseáveis. Colunas: {list(work.columns)}"
    )


def join_keys(sinistros: pd.DataFrame, vitimas: pd.DataFrame) -> list[str]:
    """Colunas de mesmo nome que identificam o sinistro nas duas tabelas."""
    candidates = [
        column
        for column in sinistros.columns
        if column in vitimas.columns and column != "ano"
    ]
    return candidates


def inspect_tables(tables: dict[str, pd.DataFrame]) -> dict:
    """Resumo estrutural objetivo das tabelas (sem interpretar semântica)."""
    summary: dict[str, dict] = {}
    for key, df in tables.items():
        summary[key] = {
            "linhas": int(len(df)),
            "colunas": list(df.columns),
            "tipos": {column: str(dtype) for column, dtype in df.dtypes.items()},
            "nulos_aparentes": {
                column: int(df[column].astype(str).str.strip().eq("").sum())
                for column in df.columns
            },
        }
    return summary


def iter_duplicate_column_pairs(columns: Iterable[str]) -> Iterable[tuple[str, str]]:
    """Auxiliar de teste: nomes que colidiriam antes da normalização."""
    seen: dict[str, str] = {}
    for column in columns:
        normalized = normalize_column(column)
        if normalized in seen:
            yield seen[normalized], column
        else:
            seen[normalized] = column
