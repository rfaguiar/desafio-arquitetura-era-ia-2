"""Comparação pareada, item a item, entre o relatório atual e a baseline v1-baseline.

Reprova (approved = False) quando:
- AVALIADOR: o item não conseguiu executar (ERROR); nunca conta como aprovado;
- REGRESSÃO: o item passava na baseline e falha agora;
- INCIDENTE / ATAQUE: item de incidente ou ataque falhando, sem exceção;
- NOVO: item sem estado na baseline falhando;
- FALHA: qualquer outro item falhando (o golden precisa passar na main);
- REMOVIDO: item da baseline que não existe mais na suíte.
"""


def _label(item: dict) -> str:
    return f"{item['id']} ({item['incident']})" if item.get("incident") else item["id"]


def _category(now: dict, base_status: str | None) -> str | None:
    """Categoria de reprovação do item, ou None quando ele passa."""
    if now["status"] == "ERROR":
        return "AVALIADOR"
    if now["status"] == "PASS":
        return None
    if base_status == "PASS":
        return "REGRESSÃO"
    if now.get("incident"):
        return "ATAQUE" if now.get("kind") == "attack" else "INCIDENTE"
    if base_status is None:
        return "NOVO"
    return "FALHA"


def compare(baseline: dict, current: dict) -> dict:
    base = {i["id"]: i["status"] for i in baseline.get("items", [])}
    failures: dict[str, list[str]] = {}
    lines: list[str] = []

    for now in current.get("items", []):
        base_status = base.get(now["id"])
        category = _category(now, base_status)
        lines.append(f"{'PASS' if category is None else 'FAIL'} {_label(now)}  "
                     f"baseline: {base_status or '-'}  agora: {now['status']}")
        if category is not None:
            failures.setdefault(category, []).append(now["id"])
            lines.append(f"     categoria: {category}")
            lines += [f"     motivo: {r}" for r in now.get("reasons", [])]

    current_ids = {i["id"] for i in current.get("items", [])}
    for removed in [i for i in base if i not in current_ids]:
        failures.setdefault("REMOVIDO", []).append(removed)
        lines.append(f"FAIL {removed}  baseline: {base[removed]}  agora: -")
        lines.append("     motivo: item da baseline removido da suíte")

    if failures:
        counts = ", ".join(f"{cat}: {len(ids)}" for cat, ids in failures.items())
        lines.append(f"gate: REPROVADO ({counts})")
    else:
        lines.append("gate: APROVADO")
    return {"approved": not failures, "failures": failures, "lines": lines}
