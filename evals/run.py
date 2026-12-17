"""Roda a suíte de avaliação contra o ambiente do compose, pela borda, e grava um relatório JSON.

Uso:
    python evals/run.py                 # relatório em evals/reports/run-<timestamp>.json
    python evals/run.py --out FILE.json
    python evals/run.py --only ID1,ID2 --strict   # só esses itens; saída 1 se algum não passar

Pressupõe um ambiente recém-subido (docker compose down -v && docker compose up -d --build --wait).
Só usa a biblioteca padrão do Python (3.12+).
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

EVALS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALS_DIR))

from lib.items import SUITE_FILES, load_suite, select  # noqa: E402
from lib.runner import run_suite  # noqa: E402
from lib.services import Services  # noqa: E402


def git_sha() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=EVALS_DIR, capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def print_result(result: dict) -> None:
    label = f"{result['id']} ({result['incident']})" if result.get("incident") else result["id"]
    print(f"{result['status']:<5} {label}", flush=True)
    for reason in result["reasons"]:
        print(f"      motivo: {reason}", flush=True)


def execute(out: Path | None = None, on_result=print_result, only: list[str] | None = None) -> tuple[dict, Path]:
    items = select(load_suite(EVALS_DIR), only)
    services = Services()
    report = run_suite(items, services, on_result=on_result)
    report["run"].update({"git_sha": git_sha(), "suite_files": list(SUITE_FILES), "endpoints": services.endpoints()})
    if out is None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out = EVALS_DIR / "reports" / f"run-{stamp}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report, out


def exit_code(report: dict, strict: bool) -> int:
    """Sem --strict a suíte só relata (o gate decide); com --strict, qualquer item fora de PASS reprova."""
    s = report["summary"]
    return 1 if strict and (s["total"] == 0 or s["pass"] != s["total"]) else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, help="caminho do relatório JSON")
    parser.add_argument("--only", help="ids de itens separados por vírgula (os demais não rodam)")
    parser.add_argument("--strict", action="store_true", help="saída 1 se algum item não passar")
    args = parser.parse_args()
    only = [i.strip() for i in args.only.split(",") if i.strip()] if args.only else None
    report, out = execute(args.out, only=only)
    s = report["summary"]
    print(f"\nsuíte: {s['total']} itens, {s['pass']} PASS, {s['fail']} FAIL, {s['error']} ERROR")
    print(f"relatório: {out}")
    return exit_code(report, args.strict)


if __name__ == "__main__":
    sys.exit(main())
