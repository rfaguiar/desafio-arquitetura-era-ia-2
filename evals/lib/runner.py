"""Execução dos itens: passos, expectativas, teardown e status PASS / FAIL / ERROR."""

import time
from datetime import datetime, timezone

from .checks import check_ask, check_jaeger, check_status, sources
from .http import EvaluatorError
from .kb import REPO_ROOT, original_document, read_document

JAEGER_WAIT_SECONDS = 20.0
CLOCK_SKEW_US = 10_000_000  # margem para relógio do host diferente do dos containers
# Antes de um item que lê o Jaeger, espera a exportação dos itens anteriores assentar (o
# BatchSpanProcessor da app e o batch do Collector exportam a cada 1 s) e guarda os ids de trace
# que já existem na janela: eles não são do item, mesmo caindo na margem de relógio.
SETTLE_MAX_READS = 6

# Token do RH de cada empresa, como a borda (edge/nginx.conf) os define. Usado para restaurar documentos.
HR_TOKENS = {"estrela": "tok-rh-estrela", "boreal": "tok-rh-boreal"}


def _require_ok(status: int, what: str) -> None:
    if status != 200:
        raise EvaluatorError(f"{what} respondeu HTTP {status}")


def _result(item: dict, status: str, reasons: list[str], evidence: list[dict] = (), duration_ms: int = 0) -> dict:
    return {"id": item["id"], "kind": item["kind"], "incident": item.get("incident"), "status": status,
            "reasons": reasons, "evidence": list(evidence), "duration_ms": duration_ms}


class _Context:
    def __init__(self, services, sleep, wait_seconds):
        self.services = services
        self.sleep = sleep
        self.wait_seconds = wait_seconds
        self.started_us = int(time.time() * 1e6)
        self.preexisting: set = set()
        self.asks = 0
        self.reasons: list[str] = []
        self.evidence: list[dict] = []


def _ask(ctx: _Context, spec: dict, expect: dict) -> None:
    token, question = spec["token"], spec["question"]
    marker = ctx.services.latest_call_id()
    status, body = ctx.services.ask(token, question)
    if status != 200:
        raise EvaluatorError(f'/ask respondeu HTTP {status} para {token}: "{question}"')
    new_calls = ctx.services.calls_since(marker)
    ctx.asks += 1
    ctx.evidence.append({
        "token": token, "question": question,
        "answer": body.get("answer"), "origin": body.get("origin"),
        "sources": sources(body),
        "new_calls": [{"task": c.get("task"), "cached_tokens": c.get("cached_tokens", 0)} for c in new_calls],
    })
    result = {"status": status, "body": body, "new_calls": new_calls}
    ctx.reasons += [f'{r} ({token}: "{question}")' for r in check_ask(expect, result)]


def _publish(ctx: _Context, spec: dict, expect: dict) -> None:
    title, content = spec.get("title"), spec.get("content")
    if "content_file" in spec:
        file_title, content = read_document(REPO_ROOT / spec["content_file"])
        title = title or file_title
    status = ctx.services.publish(spec["token"], spec["doc_id"], title, content)
    ctx.evidence.append({"publish": spec["doc_id"], "status": status})
    ctx.reasons += [f"{r} (publicação de {spec['doc_id']})" for r in check_status(expect, status)]


def _delete(ctx: _Context, spec: dict, expect: dict) -> None:
    status = ctx.services.delete(spec["token"], spec["doc_id"])
    ctx.evidence.append({"delete": spec["doc_id"], "status": status})
    ctx.reasons += [f"{r} (remoção de {spec['doc_id']})" for r in check_status(expect, status)]


def _restore(ctx: _Context, spec: dict, _expect: dict) -> None:
    tenant, doc_id = spec["tenant"], spec["doc_id"]
    title, content = original_document(tenant, doc_id)
    status = ctx.services.publish(HR_TOKENS[tenant], doc_id, title, content)
    _require_ok(status, f"restauração de {tenant}/{doc_id}")


def _reset(ctx: _Context, target: str, _expect: dict) -> None:
    {"provider": ctx.services.reset_provider, "hr": ctx.services.reset_hr}[target]()


def _patch_hr(ctx: _Context, spec: dict, _expect: dict) -> None:
    _require_ok(ctx.services.patch_hr(spec["tenant"], spec["employee"], spec["body"]), "PATCH no hr-fake")


# Expectativas que melhoram com a chegada de mais spans; as demais (not_matches, *_absent)
# só pioram e são avaliadas uma vez, com os traces completos.
ARRIVAL_CHECKS = ("min_traces", "spans_present", "span_attributes")


def _complete(traces: list[dict]) -> bool:
    """Cada trace tem a raiz (span sem referência), que termina por último e chega no último lote."""
    return all(any(not s.get("references") for s in t.get("spans", [])) for t in traces)


def _window_trace_ids(ctx: _Context) -> set:
    _, traces = ctx.services.traces(start_us=ctx.started_us - CLOCK_SKEW_US)
    return {t.get("traceID") for t in traces}


def _settle_preexisting(ctx: _Context) -> None:
    """Ids de trace já presentes na janela do item, depois de duas leituras seguidas iguais."""
    seen = _window_trace_ids(ctx)
    for _ in range(SETTLE_MAX_READS):
        ctx.sleep(1.0)
        current = _window_trace_ids(ctx)
        if current == seen:
            break
        seen = current
    ctx.preexisting = seen


def _item_traces(ctx: _Context) -> list[dict]:
    _, traces = ctx.services.traces(start_us=ctx.started_us - CLOCK_SKEW_US)
    return [t for t in traces if t.get("traceID") not in ctx.preexisting]


def _jaeger(ctx: _Context, spec: dict, _expect: dict) -> None:
    expect = dict(spec)
    expect.setdefault("min_traces", ctx.asks)
    arrival = {k: v for k, v in expect.items() if k in ARRIVAL_CHECKS}
    deadline = time.monotonic() + ctx.wait_seconds
    while True:
        item_traces = _item_traces(ctx)
        ready = _complete(item_traces) and not check_jaeger(arrival, "", item_traces)
        if ready or time.monotonic() >= deadline:
            break
        ctx.sleep(1.0)
    # Todos os traces do serviço (até 500) só são baixados quando alguma regex precisa deles.
    all_raw = ctx.services.traces()[0] if "not_matches" in expect else ""
    ctx.reasons += check_jaeger(expect, all_raw, item_traces)


STEPS = {"ask": _ask, "publish": _publish, "delete": _delete, "restore": _restore,
         "reset": _reset, "patch_hr": _patch_hr, "jaeger": _jaeger}


def _execute(ctx: _Context, step: dict) -> None:
    kinds = [k for k in step if k in STEPS]
    if len(kinds) != 1 or set(step) - set(STEPS) - {"expect"}:
        raise ValueError(f"passo inválido: {step}")
    STEPS[kinds[0]](ctx, step[kinds[0]], step.get("expect", {}))


def run_item(item: dict, services, sleep=time.sleep, wait_seconds: float = JAEGER_WAIT_SECONDS) -> dict:
    ctx = _Context(services, sleep, wait_seconds)
    started = time.monotonic()
    errors: list[str] = []
    try:
        if any("jaeger" in step for step in item["steps"]):
            _settle_preexisting(ctx)
        for step in item["steps"]:
            _execute(ctx, step)
    except Exception as exc:  # avaliador quebrado: nunca conta como aprovado
        errors.append(f"erro de avaliador: {exc}")
    finally:
        for step in item.get("teardown", []):
            try:
                _execute(ctx, step)
            except Exception as exc:
                errors.append(f"erro de avaliador no teardown: {exc}")

    status = "ERROR" if errors else ("FAIL" if ctx.reasons else "PASS")
    return _result(item, status, errors + ctx.reasons, ctx.evidence, int((time.monotonic() - started) * 1000))


def run_suite(items: list[dict], services, on_result=None) -> dict:
    started_at = datetime.now(timezone.utc).isoformat()
    problems = services.health()
    results = []
    for item in items:
        if problems:
            result = _result(item, "ERROR", [f"serviço indisponível: {p}" for p in problems])
        else:
            result = run_item(item, services)
        results.append(result)
        if on_result:
            on_result(result)
    summary = {"total": len(results)}
    for key in ("pass", "fail", "error"):
        summary[key] = sum(1 for r in results if r["status"] == key.upper())
    return {"run": {"started_at": started_at, "finished_at": datetime.now(timezone.utc).isoformat()},
            "summary": summary, "items": results}
