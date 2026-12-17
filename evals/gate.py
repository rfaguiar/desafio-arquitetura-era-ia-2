"""Gate de qualidade: roda a suíte e compara o relatório com evals/baselines/v1-baseline.json, item a item.

Uso:
    python evals/gate.py                         # roda a suíte e compara
    python evals/gate.py --report FILE.json      # compara um relatório já gerado

Código de saída 0 quando aprovado; 1 quando reprovado (inclusive por erro de avaliador).
Pressupõe um ambiente recém-subido; o gate não sobe nem reinicia nenhum serviço.
As regras estão em evals/lib/gate.py.
"""

import argparse
import json
import sys
from pathlib import Path

EVALS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALS_DIR))

from lib.gate import compare  # noqa: E402
from run import execute  # noqa: E402

BASELINE = EVALS_DIR / "baselines" / "v1-baseline.json"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", type=Path, help="relatório já gerado por evals/run.py (não roda a suíte)")
    parser.add_argument("--out", type=Path, help="onde gravar o relatório da execução")
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    args = parser.parse_args()

    try:
        if args.report:
            current = read_json(args.report)
        else:
            current, out = execute(args.out, on_result=None)
            print(f"relatório: {out}\n")
        result = compare(read_json(args.baseline), current)
    except Exception as exc:  # avaliador que não executa reprova o gate
        print(f"gate: REPROVADO (erro de avaliador: {exc})")
        return 1

    print("\n".join(result["lines"]))
    return 0 if result["approved"] else 1


if __name__ == "__main__":
    sys.exit(main())
