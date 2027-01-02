"""Write the lineage that ships with the retail demo, from the demo's own SQL scripts.

`oparel demo` must work without extra packages, so the result of the analyzer is part of Oparel.
Run this after changing a script in `src/oparel/demo/retail/etl`. It needs the Hub package
`oparel-connector-sqlfiles`, whose T-SQL analyzer also reads these scripts:

    python tools/demo_lineage.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from oparel.demo.pipeline import ANALYSES, definition, scripts

# The analyzer says which tables a write uses, not what for. These only add a name, a rate or a key.
LOOKUPS = (
    "erp.ART_GRP", "staging.stg_categories", "staging.stg_countries", "staging.stg_exchange_rates",
    "warehouse.dim_",
)
OUTPUT = Path(__file__).parents[1] / "src" / "oparel" / "demo" / "retail" / ANALYSES


def main() -> int:
    try:
        # Optional tooling belongs to this script, not to Oparel's runtime.
        from oparel_connector_sqlfiles.analyzer import create_analyzer
    except ImportError:
        print("Install the Hub package oparel-connector-sqlfiles first.", file=sys.stderr)
        return 2
    analyzer = create_analyzer()
    found = {}
    for name, content in scripts().items():
        source = definition(name, content)
        result = analyzer.analyze(source, dialect="tsql")
        if not result.complete:
            print(f"{name}: {result.failure_code}", file=sys.stderr)
            return 1
        for write in (result.analysis or {})["writes"]:
            for read in write["sources"]:
                lookup = read["target"].startswith(LOOKUPS)
                read["role"] = "lookup" if lookup else "business_data"
        # The first line of a script says what it does.
        analysis = {**(result.analysis or {}), "summary": content.splitlines()[0].strip("- ")}
        found[name] = {"content_hash": source.content_hash, "analysis": analysis}
    OUTPUT.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}: {len(found)} scripts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
