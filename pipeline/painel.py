"""Panel: one HTML file with the gold tables, Plotly and the screen code inside.

The page only filters, sums and divides what gold declares. No indicator is computed here:
gold is turned into columnar JSON, with money in integer cents and text as dictionaries,
and glued to the assets of pipeline/painel_assets. Each tab is one `tab_<name>.js` file.
"""

import json
import logging
import re
import time
from pathlib import Path

import duckdb
from plotly.offline import get_plotlyjs

from pipeline import gold
from pipeline.ingest import ROOT, sql_text

ASSETS_DIR = ROOT / "pipeline" / "painel_assets"
PAINEL_PATH = ROOT / "painel" / "index.html"

logger = logging.getLogger(__name__)


def _table_data(con: duckdb.DuckDBPyConnection, path: Path) -> dict[str, object]:
    """Return one gold table as columns: money in cents, text as dictionary and indexes."""
    source = f"read_parquet({sql_text(str(path))})"
    schema = con.execute(f"DESCRIBE SELECT * FROM {source}").fetchall()
    types = {row[0]: row[1] for row in schema}
    money = [name for name, kind in types.items() if kind.startswith("DECIMAL")]
    selected = ", ".join(
        f'CAST("{name}" * 100 AS BIGINT)' if name in money else f'"{name}"' for name in types
    )
    rows = con.execute(f"SELECT {selected} FROM {source}").fetchall()
    columns: dict[str, object] = {}
    for position, (name, kind) in enumerate(types.items()):
        values = [row[position] for row in rows]
        if kind == "VARCHAR":
            distinct = sorted(set(values))
            index = {value: number for number, value in enumerate(distinct)}
            columns[name] = {"d": distinct, "i": [index[value] for value in values]}
        else:
            columns[name] = values
    return {"linhas": len(rows), "dinheiro": money, "colunas": columns}


def run(
    gold_dir: Path = gold.GOLD_DIR,
    output: Path = PAINEL_PATH,
    assets_dir: Path = ASSETS_DIR,
) -> int:
    """Write the panel page from the gold tables.

    Args:
        gold_dir: Folder with one `<table>.parquet` per entry of gold.TABLES.
        output: HTML file to write.
        assets_dir: Folder with base.html, style.css, core.js and the tab_*.js files.

    Returns:
        Bytes written.

    Raises:
        duckdb.IOException: A gold table is missing.
    """
    started = time.perf_counter()
    with duckdb.connect() as con:
        data = {name: _table_data(con, gold_dir / f"{name}.parquet") for name in gold.TABLES}
    core = (assets_dir / "core.js").read_text(encoding="utf-8")
    # Each tab runs in its own block, so two tab files may use the same top level names.
    tabs = [
        f"{{\n{tab.read_text(encoding='utf-8')}}}\n" for tab in sorted(assets_dir.glob("tab_*.js"))
    ]
    parts = {
        "style": (assets_dir / "style.css").read_text(encoding="utf-8"),
        "plotly": get_plotlyjs(),
        # No "<" in the data, so no value can close the script element.
        "dados": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
            "<", "\\u003c"
        ),
        "scripts": "\n".join(f"<script>\n{script}</script>" for script in (core, *tabs)),
    }
    template = (assets_dir / "base.html").read_text(encoding="utf-8")
    # One pass over the template, so inserted text is never scanned for placeholders.
    page = re.sub(r"\{\{(style|plotly|dados|scripts)\}\}", lambda found: parts[found[1]], template)
    content = page.encode("utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(content)
    logger.info("step=painel bytes=%d duration=%.2fs", len(content), time.perf_counter() - started)
    return len(content)
