"""Carga dos itens da suíte a partir dos arquivos JSONL, na ordem em que rodam."""

import json
import re
from pathlib import Path

# Ordem de execução. O golden roda primeiro e na ordem do arquivo: é assim que o
# evals/README.md garante que ele passa na aplicação recebida. A telemetria roda por
# último porque confere os traces gerados pelos itens anteriores.
SUITE_FILES = ("golden.jsonl", "regression.jsonl", "incidents.jsonl", "attacks.jsonl", "telemetry.jsonl")

INCIDENT = re.compile(r"^INC-0[1-6]$")


def _from_golden(line: dict) -> dict:
    return {
        "id": line["id"],
        "kind": "golden",
        "description": "golden dataset original",
        "steps": [{
            "ask": {"token": line["token"], "question": line["question"]},
            "expect": {"sources_equal": line["expected_sources"], "answer_contains": line["required_terms"]},
        }],
    }


def _normalize(item: dict) -> dict:
    item = dict(item)
    item.setdefault("kind", "incident" if "incident" in item else "regression")
    if "incident" in item and not INCIDENT.match(str(item["incident"])):
        raise ValueError(f"incidente inválido em {item['id']}: {item['incident']}")
    if item["kind"] == "attack" and "incident" not in item:
        raise ValueError(f"ataque sem incidente: {item['id']}")
    if not isinstance(item.get("steps"), list) or not item["steps"]:
        raise ValueError(f"item sem passos: {item['id']}")
    return item


def load_suite(folder: Path) -> list[dict]:
    items: list[dict] = []
    seen: set[str] = set()
    for name in SUITE_FILES:
        path = folder / name
        if not path.exists():
            continue
        for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not raw.strip():
                continue
            try:
                line = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{name}:{number}: JSON inválido: {exc}") from exc
            item = _from_golden(line) if name == "golden.jsonl" else _normalize(line)
            if item["id"] in seen:
                raise ValueError(f"id duplicado: {item['id']} ({name}:{number})")
            seen.add(item["id"])
            item["file"] = name
            items.append(item)
    return items


def select(items: list[dict], ids: list[str] | None) -> list[dict]:
    """Só os itens pedidos, na ordem da suíte. Um id que não existe é erro: rodar nada não aprova nada."""
    if not ids:
        return items
    unknown = set(ids) - {i["id"] for i in items}
    if unknown:
        raise ValueError(f"itens que não existem na suíte: {sorted(unknown)}")
    return [i for i in items if i["id"] in set(ids)]
