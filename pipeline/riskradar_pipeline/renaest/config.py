"""Parâmetros do estudo RENAEST.

Todos os limites, limiares e parâmetros de clusterização usados no estudo ficam
aqui, para que o veredito por UF e o build da camada sejam auditáveis.
Nenhum número deve ficar espalhado pelo código.
"""

from __future__ import annotations

from pathlib import Path

# Raiz do repositório, resolvida a partir deste arquivo. Assim o estudo roda
# igual a partir da raiz ou de `pipeline/`, sem depender do diretório atual.
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_ROOT = PROJECT_ROOT / "pipeline" / "data"
DOCS_ROOT = PROJECT_ROOT / "docs"

# ---------------------------------------------------------------------------
# Dados de entrada
# ---------------------------------------------------------------------------

# ZIP oficial do RENAEST dentro de pipeline/data/raw/renaest/.
RENAEST_RAW_DIR = DATA_ROOT / "raw" / "renaest"
RENAEST_ZIP_GLOB = "renaest_dabertos_*.zip"
RENAEST_CSV_CACHE = DATA_ROOT / "cache" / "renaest"

# Nome lógico de cada tabela dentro do ZIP (comparação sem acento/caixa).
TABLE_ALIASES = {
    "sinistros": "sinistros",
    # A publicação real chama a tabela de Sinistros de "Acidentes".
    "acidentes": "sinistros",
    "localidade": "localidade",
    "tipoveiculo": "tipoveiculo",
    "vitimas": "vitimas",
}

# ---------------------------------------------------------------------------
# Recorte geográfico
# ---------------------------------------------------------------------------

NORTHEAST_UFS = ["MA", "PI", "CE", "RN", "PB", "PE", "AL", "SE", "BA"]

BRAZIL_BOUNDS = {
    "lat_min": -34.0,
    "lat_max": 6.0,
    "lng_min": -75.0,
    "lng_max": -33.0,
}

# Retângulos aproximados das UFs do Nordeste. São deliberadamente generosos:
# servem para detectar coordenada trocada/fora do estado, não para substituir
# a malha do IBGE.
UF_BOUNDS = {
    "MA": {"lat_min": -10.6, "lat_max": -0.9, "lng_min": -49.0, "lng_max": -41.7},
    "PI": {"lat_min": -11.2, "lat_max": -2.6, "lng_min": -46.2, "lng_max": -40.2},
    "CE": {"lat_min": -8.0, "lat_max": -2.6, "lng_min": -41.6, "lng_max": -37.0},
    "RN": {"lat_min": -7.1, "lat_max": -4.5, "lng_min": -38.8, "lng_max": -34.7},
    "PB": {"lat_min": -8.4, "lat_max": -5.9, "lng_min": -38.9, "lng_max": -34.7},
    "PE": {"lat_min": -9.6, "lat_max": -7.1, "lng_min": -41.5, "lng_max": -34.7},
    "AL": {"lat_min": -10.6, "lat_max": -8.7, "lng_min": -38.4, "lng_max": -35.0},
    "SE": {"lat_min": -11.7, "lat_max": -9.4, "lng_min": -38.4, "lng_max": -36.3},
    "BA": {"lat_min": -18.5, "lat_max": -8.4, "lng_min": -46.9, "lng_max": -37.2},
}

# ---------------------------------------------------------------------------
# Período
# ---------------------------------------------------------------------------

FIRST_YEAR = 2018
# O ano corrente do estudo é lido do próprio dado. 2026 é tratado como parcial
# (o ZIP mais recente publicado cobre até maio/2026).
CURRENT_YEAR = 2026
# Anos completos usados no veredito: os N mais recentes antes do ano corrente.
RECENT_COMPLETE_YEARS = 3

# ---------------------------------------------------------------------------
# Qualidade de coordenadas
# ---------------------------------------------------------------------------

# Um mesmo par (lat, lng) repetido ao menos N vezes é tratado como suspeito de
# ser centroide de município / valor padrão. 20 é alto o bastante para não
# punir um cruzamento movimentado e baixo o bastante para pegar centroides.
SUSPICIOUS_MIN_REPEATS = 20
# Também marcamos como suspeito o par que domina mais de X% dos registros do
# mesmo município (coordenada única para o município inteiro).
SUSPICIOUS_DOMINANCE_PCT = 0.50

# ---------------------------------------------------------------------------
# Métricas e veredito por UF
# ---------------------------------------------------------------------------

# Critérios configuráveis do veredito (Fase 4).
VIABILITY = {
    "min_recent_years": 3,          # anos completos recentes com envio
    "min_valid_coord_pct": 0.30,    # 30% das coordenadas válidas e não suspeitas
    "min_valid_records": 3000,      # registros válidos somados nos anos recentes
    # Queda abrupta: volume do ano < X% da mediana dos 3 anos anteriores.
    "drop_pct": 0.35,
    # Um ano conta como "com envio" se tem ao menos este volume no NE.
    "min_records_per_year": 100,
}

# ---------------------------------------------------------------------------
# Clusterização (DBSCAN por UF+município)
# ---------------------------------------------------------------------------

EARTH_RADIUS_M = 6_371_000.0
DBSCAN_EPS_OPTIONS_M = [100, 150, 300]
DBSCAN_MIN_SAMPLES_OPTIONS = [3, 5]
# Par recomendado para vias urbanas (justificado em docs/DECISIONS.md).
RECOMMENDED_EPS_M = 150
RECOMMENDED_MIN_SAMPLES = 5
# Estabilidade: dois hotspots de anos diferentes se sobrepõem se o centro de um
# está a até este raio do centro do outro.
STABILITY_MATCH_RADIUS_M = 300.0

# Percentil do raio visual do hotspot e limites, iguais aos da PRF.
RADIUS_PERCENTILE = 90
RADIUS_MIN_M = 100
RADIUS_MAX_M = 500

# Score de severidade — MESMOS pesos da PRF, mas cortes calculados só no RENAEST.
SEVERITY_WEIGHTS = {"sem_vitimas": 1, "feridos": 4, "mortos": 13}
LEVEL_PERCENTILES = {"medio": 50, "alto": 80, "critico": 95}
LEVELS = ["baixo", "medio", "alto", "critico"]

# ---------------------------------------------------------------------------
# Saídas
# ---------------------------------------------------------------------------

METRICS_DIR = DOCS_ROOT / "renaest_metricas"
ESTRUTURA_OUT = DOCS_ROOT / "RENAEST_ESTRUTURA.md"
RELATORIO_OUT = DOCS_ROOT / "RENAEST_VIABILIDADE.md"
HOTSPOTS_OUT = DATA_ROOT / "processed" / "hotspots_renaest.json"
SCHEMA_VERSION = 2
COORD_DECIMALS = 5
HOTSPOT_ID_DIGITS = 4
TOP_ITEMS = 3
MAX_JSON_BYTES_WARN = 8 * 1024 * 1024

# ---------------------------------------------------------------------------
# Texto
# ---------------------------------------------------------------------------

# Valores que representam ausência de informação. A comparação é feita no
# texto normalizado (minúsculo, sem acento).
MISSING_TOKENS = {
    "",
    "nan",
    "none",
    "null",
    "na",
    "n/a",
    "nao informado",
    "nao informada",
    "sem informacao",
    "ignorado",
    "ignorada",
    "desconhecido",
    "desconhecida",
    "outros",
    "outro",
    "-",
    "--",
    "0",
}
