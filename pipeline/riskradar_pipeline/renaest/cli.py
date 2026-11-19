"""CLI do estudo RENAEST (independente da CLI da PRF)."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from . import analysis, config
from .inspect import gerar_estrutura
from .load import find_zip, inventory_zip

logger = logging.getLogger("riskradar.renaest")


def _zip(args) -> Path:
    return Path(args.zip) if args.zip else find_zip()


def _cmd_inspect(args) -> int:
    zip_path = _zip(args)
    text = gerar_estrutura(zip_path, Path(args.out))
    print(text[:2000])
    return 0


def _cmd_cache(args) -> int:
    zip_path = _zip(args)
    inventory = inventory_zip(zip_path)
    result = analysis.construir_caches(zip_path, inventory, force=args.force)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    return 0


def _localidade() -> "object":
    import pandas as pd

    path = Path(config.RENAEST_CSV_CACHE) / "localidade.pkl"
    if not path.exists():
        raise FileNotFoundError(
            f"Mapa de localidades ausente em {path}; rode o comando `cache` primeiro."
        )
    return pd.read_pickle(path)


def _cmd_metrics(args) -> int:
    result = analysis.rodar_metricas(localidade=_localidade())
    print(json.dumps({name: len(table) for name, table in result.items()}, indent=2))
    return 0


def _cmd_clusters(args) -> int:
    result = analysis.rodar_clusters()
    print(
        json.dumps(
            {
                "hotspots": int(len(result["hotspots"])),
                "sinistros_em_hotspots": result["total_sinistros_em_hotspots"],
                "cortes": result["cortes"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def _cmd_layer(args) -> int:
    import pandas as pd

    metricas_dir = Path(config.METRICS_DIR)
    vereditos = pd.read_csv(metricas_dir / "veredito_por_uf.csv")
    hotspots = pd.read_pickle(metricas_dir / "hotspots_recomendado.pkl")
    cortes = {}
    resumo_csv = metricas_dir / "cluster_resumo_parametros.csv"
    # Cortes recalculados a partir dos hotspots (fonte única).
    from .export import assign_levels

    if not hotspots.empty:
        hotspots, cortes = assign_levels(hotspots)
    result = analysis.gerar_camada(
        hotspots,
        vereditos,
        cortes,
        total_accidents=int(hotspots["n_acidentes"].sum()) if not hotspots.empty else 0,
        arquivo_origem=_zip(args).name,
    )
    print(json.dumps(result["output"], indent=2))
    return 0


def _cmd_recife(args) -> int:
    from .recife import validar_recife

    result = validar_recife(args.dir)
    print(result.to_string(index=False))
    return 0


def _cmd_all(args) -> int:
    zip_path = _zip(args)
    inventory = inventory_zip(zip_path)
    print("== caches ==")
    print(json.dumps(analysis.construir_caches(zip_path, inventory, force=args.force), indent=2, default=str))
    print("== métricas ==")
    analysis.rodar_metricas(localidade=_localidade())
    print("== clusters ==")
    clusters = analysis.rodar_clusters()
    print(json.dumps({"hotspots": int(len(clusters["hotspots"])), "cortes": clusters["cortes"]}, indent=2))
    print("== camada ==")
    import pandas as pd

    vereditos = pd.read_csv(Path(config.METRICS_DIR) / "veredito_por_uf.csv")
    result = analysis.gerar_camada(
        clusters["hotspots"],
        vereditos,
        clusters["cortes"],
        total_accidents=clusters["total_sinistros_em_hotspots"],
        arquivo_origem=zip_path.name,
    )
    print(json.dumps(result["output"], indent=2))
    print("== estrutura ==")
    gerar_estrutura(zip_path)
    print("== relatório ==")
    from .report import gerar_relatorio

    gerar_relatorio(zip_path.name)
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m riskradar_pipeline.renaest.cli",
        description="Estudo de viabilidade do RENAEST como fonte complementar.",
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    for name, func, help_text in (
        ("inspect", _cmd_inspect, "documenta a estrutura real do ZIP"),
        ("cache", _cmd_cache, "filtra o ZIP e grava caches locais por UF"),
        ("metrics", _cmd_metrics, "calcula métricas de viabilidade"),
        ("clusters", _cmd_clusters, "compara parâmetros de DBSCAN e estabilidade"),
        ("layer", _cmd_layer, "gera hotspots_renaest.json"),
        ("recife", _cmd_recife, "compara volumes com os chamados da CTTU/Recife"),
        ("all", _cmd_all, "executa tudo em sequência"),
    ):
        subparser = sub.add_parser(name, help=help_text)
        subparser.set_defaults(func=func)
        subparser.add_argument("--zip", default=None, help="caminho do ZIP do RENAEST")
        if name in {"inspect", "cache", "all"}:
            subparser.add_argument("--force", action="store_true", help="reconstrói o cache")
        if name == "inspect":
            subparser.add_argument("--out", default=str(config.ESTRUTURA_OUT))
        if name == "recife":
            subparser.add_argument(
                "--dir", required=True, help="diretório com acidentes-AAAA.csv da CTTU"
            )

    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
