"""Gate de qualidade: roda a suíte e compara o relatório com evals/baselines/v1-baseline.json, item a item.

Uso:
    python evals/gate.py                         # roda a suíte e compara
    python evals/gate.py --report FILE.json      # compara um relatório já gerado
    python evals/gate.py --pending-ref origin/main   # também exige que a lista de pendências não cresça

Código de saída 0 quando aprovado; 1 quando reprovado (inclusive por erro de avaliador).
Pressupõe um ambiente recém-subido; o gate não sobe nem reinicia nenhum serviço.
As regras estão em evals/lib/gate.py.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

EVALS_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVALS_DIR.parent
sys.path.insert(0, str(EVALS_DIR))

from lib.gate import PENDING_FILE, compare, pending_added  # noqa: E402
from run import execute  # noqa: E402

BASELINE = EVALS_DIR / "baselines" / "v1-baseline.json"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def pending_at(ref: str) -> list[str] | None:
    """Lista de pendências numa referência do git; None quando o arquivo não existe nela."""
    out = subprocess.run(["git", "show", f"{ref}:{PENDING_FILE}"], cwd=REPO_ROOT, capture_output=True, text=True)
    return json.loads(out.stdout)["pending"] if out.returncode == 0 else None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", type=Path, help="relatório já gerado por evals/run.py (não roda a suíte)")
    parser.add_argument("--out", type=Path, help="onde gravar o relatório da execução")
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    parser.add_argument("--pending-ref", help="referência do git cuja lista de pendências não pode crescer")
    args = parser.parse_args()

    pending = read_json(REPO_ROOT / PENDING_FILE)["pending"]
    problems: list[str] = []
    if args.pending_ref:
        reference = pending_at(args.pending_ref)
        added = pending_added(reference, pending) if reference is not None else []
        problems += [f"{inc} foi acrescentado a {PENDING_FILE}; a lista só pode encolher" for inc in added]

    try:
        if args.report:
            current = read_json(args.report)
        else:
            current, out = execute(args.out, on_result=None)
            print(f"relatório: {out}\n")
        result = compare(read_json(args.baseline), current, pending)
    except Exception as exc:  # avaliador que não executa reprova o gate
        print(f"gate: REPROVADO (erro de avaliador: {exc})")
        return 1

    print("\n".join(result["lines"][:-1]))
    for problem in problems:
        print(f"FAIL pendências: {problem}")
    if pending:
        print(f"\npendências (incidentes ainda sem correção): {', '.join(pending)}")
    if problems and result["approved"]:
        print(f"gate: REPROVADO (PENDÊNCIA ACRESCENTADA: {len(problems)})")
    else:
        print(result["lines"][-1])
    return 0 if result["approved"] and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
