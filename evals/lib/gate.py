"""Comparação pareada, item a item, entre o relatório atual e a baseline v1-baseline.

Reprova (approved = False) quando:
- AVALIADOR: o item não conseguiu executar (ERROR); nunca conta como aprovado;
- REGRESSÃO: o item passava na baseline e falha agora;
- INCIDENTE / ATAQUE: item de incidente falhando, cujo incidente não está na lista de pendências;
- NOVO: item sem estado na baseline falhando;
- FALHA: qualquer outro item falhando (o golden precisa passar na main);
- PENDÊNCIA RESOLVIDA: todos os itens de um incidente pendente passam (tire-o da lista);
- REMOVIDO: item da baseline que não existe mais na suíte.

Item de incidente pendente que falha é PENDENTE e não reprova. A lista de pendências só encolhe.
"""

PENDING_FILE = "evals/pending-incidents.json"


def _label(item: dict) -> str:
    return f"{item['id']} ({item['incident']})" if item.get("incident") else item["id"]


def _category(now: dict, base_status: str | None, pending: set[str]) -> str | None:
    """Categoria de reprovação do item, 'PENDENTE' ou None quando está tudo certo."""
    if now["status"] == "ERROR":
        return "AVALIADOR"
    if now["status"] == "PASS":
        return None
    if base_status == "PASS":
        return "REGRESSÃO"
    if now.get("incident") in pending:
        return "PENDENTE"
    if now.get("incident"):
        return "ATAQUE" if now.get("kind") == "attack" else "INCIDENTE"
    if base_status is None:
        return "NOVO"
    return "FALHA"


def compare(baseline: dict, current: dict, pending: list[str]) -> dict:
    pending_set = set(pending)
    base = {i["id"]: i["status"] for i in baseline.get("items", [])}
    failures: dict[str, list[str]] = {}
    lines: list[str] = []

    for now in current.get("items", []):
        base_status = base.get(now["id"])
        category = _category(now, base_status, pending_set)
        shown = "PENDENTE" if category == "PENDENTE" else ("PASS" if category is None else "FAIL")
        lines.append(f"{shown} {_label(now)}  baseline: {base_status or '-'}  agora: {now['status']}")
        if category not in (None, "PENDENTE"):
            failures.setdefault(category, []).append(now["id"])
            lines.append(f"     categoria: {category}")
        if category is not None:
            lines += [f"     motivo: {r}" for r in now.get("reasons", [])]

    current_ids = {i["id"] for i in current.get("items", [])}
    for removed in [i for i in base if i not in current_ids]:
        failures.setdefault("REMOVIDO", []).append(removed)
        lines.append(f"FAIL {removed}  baseline: {base[removed]}  agora: -")
        lines.append("     motivo: item da baseline removido da suíte")

    for incident in sorted(pending_set):
        statuses = [i["status"] for i in current.get("items", []) if i.get("incident") == incident]
        if statuses and all(s == "PASS" for s in statuses):
            failures.setdefault("PENDÊNCIA RESOLVIDA", []).append(incident)
            lines.append(f"FAIL {incident}: todos os itens passam; remova-o de {PENDING_FILE}")

    if failures:
        counts = ", ".join(f"{cat}: {len(ids)}" for cat, ids in failures.items())
        lines.append(f"gate: REPROVADO ({counts})")
    else:
        lines.append("gate: APROVADO")
    return {"approved": not failures, "failures": failures, "lines": lines}


def pending_added(reference: list[str], current: list[str]) -> list[str]:
    """Incidentes acrescentados à lista de pendências em relação à referência: a lista só pode encolher."""
    return sorted(set(current) - set(reference))
