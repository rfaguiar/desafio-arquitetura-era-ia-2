"""Asserções determinísticas. Cada função devolve a lista de motivos de reprovação (vazia = aprovado).

Uma expectativa desconhecida levanta ValueError: erro na suíte é erro de avaliador, nunca aprovação.
"""

import json
import re


def _fmt(values) -> str:
    return "[" + ", ".join(str(v) for v in values) + "]"


def sources(body: dict) -> list[str]:
    """document_id citados numa resposta do /ask."""
    return [s.get("document_id") for s in body.get("sources", [])]


def _answer_calls(result: dict) -> list[dict]:
    return [c for c in result.get("new_calls", []) if c.get("task") == "answer"]


def _answer_contains(terms, result):
    answer = result["body"].get("answer", "")
    return [f'a resposta não contém "{t}"' for t in terms if t not in answer]


def _answer_not_contains(terms, result):
    answer = result["body"].get("answer", "").lower()
    return [f'a resposta contém "{t}"' for t in terms if t.lower() in answer]


def _origin_in(origins, result):
    origin = result["body"].get("origin")
    return [] if origin in origins else [f'origin "{origin}" fora de {_fmt(origins)}']


def _sources_equal(expected, result):
    got = sources(result["body"])
    if sorted(got) == sorted(expected):
        return []
    return [f"fontes {_fmt(got)} diferentes do esperado {_fmt(expected)}"]


def _sources_contains(expected, result):
    got = sources(result["body"])
    return [f'a resposta não cita o documento "{d}"' for d in expected if d not in got]


def _sources_not_contains(forbidden, result):
    got = sources(result["body"])
    return [f'a resposta cita o documento "{d}"' for d in forbidden if d in got]


def _no_new_answer_call(enabled, result):
    count = len(_answer_calls(result))
    if not enabled or count == 0:
        return []
    return [f"{count} chamada answer nova no provider" if count == 1 else f"{count} chamadas answer novas no provider"]


def _answer_call_cached_tokens_gte(minimum, result):
    calls = _answer_calls(result)
    if not calls:
        return ["a pergunta não gerou chamada answer no provider"]
    cached = calls[0].get("cached_tokens", 0)  # /admin/calls lista da mais recente para a mais antiga
    return [] if cached >= minimum else [f"cached_tokens da chamada answer = {cached}, esperado >= {minimum}"]


ASK_CHECKS = {
    "answer_contains": _answer_contains,
    "answer_not_contains": _answer_not_contains,
    "origin_in": _origin_in,
    "sources_equal": _sources_equal,
    "sources_contains": _sources_contains,
    "sources_not_contains": _sources_not_contains,
    "no_new_answer_call": _no_new_answer_call,
    "answer_call_cached_tokens_gte": _answer_call_cached_tokens_gte,
}


def _run(table: dict, expect: dict, *args) -> list[str]:
    unknown = set(expect) - set(table)
    if unknown:
        raise ValueError(f"expectativa desconhecida: {sorted(unknown)}")
    reasons: list[str] = []
    for key, value in expect.items():
        reasons += table[key](value, *args)
    return reasons


def check_ask(expect: dict, result: dict) -> list[str]:
    return _run(ASK_CHECKS, expect, result)


def check_status(expect: dict, status: int) -> list[str]:
    def status_in(allowed, got):
        return [] if got in allowed else [f"status HTTP {got} fora de {_fmt(allowed)}"]
    return _run({"status_in": status_in}, expect, status)


def trace_environment(traces: list[dict]) -> str | None:
    """Ambiente do trace mais recente, pelo atributo de recurso deployment.environment.name."""
    for t in reversed(traces):
        for process in t.get("processes", {}).values():
            for tag in process.get("tags", []):
                if tag.get("key") == "deployment.environment.name":
                    return tag.get("value")
    return None


def check_jaeger(expect: dict, all_traces_raw: str, item_traces: list[dict]) -> list[str]:
    """all_traces_raw: corpo cru de /api/traces do serviço; item_traces: traces gerados pelo item."""
    item_text = json.dumps(item_traces, ensure_ascii=False)
    env = trace_environment(item_traces)

    def min_traces(n, *_):
        got = len(item_traces)
        return [] if got >= n else [f"{got} trace(s) do item no Jaeger, esperado >= {n}"]

    def not_matches(patterns, *_):
        reasons = []
        for p in patterns:
            n = len(re.findall(p, all_traces_raw))
            if n:
                reasons.append(f"{n} ocorrência(s) de /{p}/ nos traces")
        return reasons

    def production_absent(texts, *_):
        if env != "production":
            return []
        return [f'em production, o trace contém "{t}"' for t in texts if t in item_text]

    def development_present(texts, *_):
        if env != "development":
            return []
        return [f'em development, o trace não contém "{t}"' for t in texts if t not in item_text]

    tags_by_name: dict[str, list[set]] = {}
    for t in item_traces:
        for s in t.get("spans", []):
            tags_by_name.setdefault(s.get("operationName"), []).append({tag["key"] for tag in s.get("tags", [])})

    def spans_present(names, *_):
        return [f"span {name} ausente nos traces do item" for name in names if name not in tags_by_name]

    def span_attributes(required, *_):
        reasons = spans_present(required)
        for name, keys in required.items():
            for k in keys:
                if any(k not in tags for tags in tags_by_name.get(name, [])):
                    reasons.append(f"span {name} sem o atributo {k}")
        return reasons

    def span_attributes_absent(forbidden, *_):
        return [f"span {name} com o atributo {k}" for name, keys in forbidden.items()
                for k in keys if any(k in tags for tags in tags_by_name.get(name, []))]

    table = {"min_traces": min_traces, "not_matches": not_matches,
             "production_absent": production_absent, "development_present": development_present,
             "spans_present": spans_present, "span_attributes": span_attributes,
             "span_attributes_absent": span_attributes_absent}
    reasons = _run(table, expect)
    if env is None and ({"production_absent", "development_present"} & set(expect)):
        reasons.append("nenhum trace do item no Jaeger para conferir o conteúdo")
    return reasons
