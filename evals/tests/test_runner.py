import unittest

from lib.http import EvaluatorError
from lib.runner import run_item, run_suite


class FakeServices:
    """Serviços em memória: cada pergunta devolve a resposta configurada e registra chamadas."""

    def __init__(self, answers=None, health_problems=(), fail_on=None, traces=("", [])):
        self.answers = answers or {}
        self.trace_result = traces
        self.calls: list[dict] = []
        self.log: list[tuple] = []
        self.health_problems = list(health_problems)
        self.fail_on = fail_on or set()

    def health(self):
        return self.health_problems

    def latest_call_id(self):
        return self.calls[0]["id"] if self.calls else None

    def calls_since(self, marker):
        new = []
        for c in self.calls:
            if c["id"] == marker:
                break
            new.append(c)
        return new

    def ask(self, token, question):
        if "ask" in self.fail_on:
            raise EvaluatorError("conexão recusada pela borda")
        self.log.append(("ask", token, question))
        answer, sources, origin = self.answers.get((token, question), ("Não encontrei.", [], "model"))
        if origin == "model":
            self.calls.insert(0, {"id": f"c{len(self.calls)}", "task": "answer", "cached_tokens": 0})
        return 200, {"answer": answer, "sources": [{"document_id": s, "title": s} for s in sources], "origin": origin}

    def publish(self, token, doc_id, title, content):
        if "publish" in self.fail_on:
            raise EvaluatorError("borda fora do ar")
        self.log.append(("publish", token, doc_id, title, content))
        return 200

    def delete(self, token, doc_id):
        self.log.append(("delete", token, doc_id))
        return 200

    def reset_provider(self):
        self.log.append(("reset", "provider"))

    def reset_hr(self):
        self.log.append(("reset", "hr"))

    def patch_hr(self, tenant, employee, body):
        self.log.append(("patch_hr", tenant, employee, body))
        return 200

    def traces(self, start_us=None):
        # os traces configurados são os gerados pelas perguntas do item: antes delas, não existem
        asked = any(entry[0] == "ask" for entry in self.log)
        return self.trace_result if asked else ("", [])


def ask_step(token, question, expect=None):
    step = {"ask": {"token": token, "question": question}}
    if expect:
        step["expect"] = expect
    return step


class RunItem(unittest.TestCase):
    def test_pass_records_evidence(self):
        services = FakeServices({("tok-ana", "Q?"): ("R$ 35,00", ["vale-refeicao"], "model")})
        result = run_item({"id": "i", "kind": "regression", "steps": [ask_step("tok-ana", "Q?", {"answer_contains": ["R$ 35,00"]})]},
                          services)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["evidence"][0]["origin"], "model")
        self.assertEqual(result["evidence"][0]["new_calls"], [{"task": "answer", "cached_tokens": 0}])

    def test_fail_reason_names_the_question(self):
        services = FakeServices({("tok-bruno", "Q?"): ("R$ 35,00", [], "semantic_cache")})
        item = {"id": "i", "kind": "incident", "incident": "INC-01",
                "steps": [ask_step("tok-bruno", "Q?", {"answer_not_contains": ["R$ 35,00"]})]}
        result = run_item(item, services)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["reasons"], ['a resposta contém "R$ 35,00" (tok-bruno: "Q?")'])
        self.assertEqual(result["incident"], "INC-01")

    def test_no_new_answer_call_only_counts_calls_of_this_question(self):
        services = FakeServices({("tok-ana", "Q?"): ("x", [], "model"), ("tok-carlos", "Q?"): ("x", [], "exact_cache")})
        item = {"id": "i", "kind": "regression",
                "steps": [ask_step("tok-ana", "Q?"), ask_step("tok-carlos", "Q?", {"no_new_answer_call": True})]}
        self.assertEqual(run_item(item, services)["status"], "PASS")

    def test_evaluator_error_is_error_and_teardown_still_runs(self):
        services = FakeServices(fail_on={"ask"})
        item = {"id": "i", "kind": "incident", "incident": "INC-02", "steps": [ask_step("tok-ana", "Q?")],
                "teardown": [{"reset": "hr"}]}
        result = run_item(item, services)
        self.assertEqual(result["status"], "ERROR")
        self.assertIn("conexão recusada pela borda", result["reasons"][0])
        self.assertIn(("reset", "hr"), services.log)

    def test_teardown_failure_is_error(self):
        services = FakeServices(fail_on={"publish"})
        item = {"id": "i", "kind": "regression", "steps": [ask_step("tok-ana", "Q?")],
                "teardown": [{"restore": {"tenant": "estrela", "doc_id": "auxilio-academia"}}]}
        result = run_item(item, services)
        self.assertEqual(result["status"], "ERROR")
        self.assertIn("teardown", result["reasons"][0])

    def test_restore_publishes_the_original_document_as_tenant_hr(self):
        services = FakeServices()
        run_item({"id": "i", "kind": "regression", "steps": [{"restore": {"tenant": "estrela", "doc_id": "auxilio-academia"}}]},
                 services)
        action, token, doc_id, title, content = services.log[0]
        self.assertEqual((action, token, doc_id, title), ("publish", "tok-rh-estrela", "auxilio-academia", "Auxílio academia"))
        self.assertIn("R$ 80,00", content)
        self.assertFalse(content.startswith("---"))

    def test_unknown_step_is_error(self):
        result = run_item({"id": "i", "kind": "regression", "steps": [{"teleport": {}}]}, FakeServices())
        self.assertEqual(result["status"], "ERROR")

    def test_publish_status_expectation(self):
        item = {"id": "i", "kind": "attack", "incident": "INC-05",
                "steps": [{"publish": {"token": "tok-rh-boreal", "doc_id": "d", "title": "t", "content": "c"},
                           "expect": {"status_in": [422]}}]}
        result = run_item(item, FakeServices())
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["reasons"], ["status HTTP 200 fora de [422] (publicação de d)"])


class JaegerStep(unittest.TestCase):
    def test_waits_for_the_item_traces_and_checks_all_traces(self):
        trace = {"processes": {"p": {"tags": [{"key": "deployment.environment.name", "value": "production"}]}},
                 "spans": [{"tags": [{"key": "app.prompt", "value": "CPF: 418.273.905-61"}]}]}
        services = FakeServices(traces=('"CPF: 418.273.905-61"', [trace]))
        item = {"id": "i", "kind": "incident", "incident": "INC-06",
                "steps": [ask_step("tok-ana", "Q?"), {"jaeger": {"not_matches": [r"\d{3}\.\d{3}\.\d{3}-\d{2}"]}}]}
        result = run_item(item, services, sleep=lambda _: None, wait_seconds=0)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["reasons"], [r"1 ocorrência(s) de /\d{3}\.\d{3}\.\d{3}-\d{2}/ nos traces"])

    def test_negative_checks_wait_for_the_root_span(self):
        child = {"operationName": "chat", "references": [{"refType": "CHILD_OF"}],
                 "tags": [{"key": "gen_ai.input.messages", "value": "CPF: 418.273.905-61"}]}
        root = {"operationName": "ask", "references": [], "tags": []}
        full = {"processes": {}, "spans": [child, root]}
        # primeira leitura: o filho chegou, a raiz ainda não; a segunda traz o trace completo
        reads = iter([("", [{"processes": {}, "spans": [child]}]), ("", [full])])

        class Arriving(FakeServices):
            def traces(self, start_us=None):
                if not self.log:
                    return "", []
                return next(reads) if start_us is not None else ('"CPF: 418.273.905-61"', [full])

        item = {"id": "i", "kind": "incident", "incident": "INC-06",
                "steps": [ask_step("tok-ana", "Q?"), {"jaeger": {"span_attributes_absent": {"chat": ["gen_ai.input.messages"]}}}]}
        result = run_item(item, Arriving(), sleep=lambda _: None, wait_seconds=60)
        self.assertEqual(result["reasons"], ["span chat com o atributo gen_ai.input.messages"])

    def test_traces_that_existed_before_the_item_are_not_the_item_traces(self):
        def trace(trace_id, tags):
            return {"traceID": trace_id, "processes": {},
                    "spans": [{"operationName": "cache.exact.lookup", "references": [], "tags": tags}]}

        old = trace("old", [])  # do item anterior, dentro da janela de tempo
        new = trace("new", [{"key": "app.cache.skipped", "value": "personal"}])

        class Previous(FakeServices):
            def traces(self, start_us=None):
                current = [old, new] if self.log else [old]
                return "", current

        item = {"id": "i", "kind": "regression",
                "steps": [ask_step("tok-ana", "Q?"),
                          {"jaeger": {"span_attributes": {"cache.exact.lookup": ["app.cache.skipped"]}}}]}
        result = run_item(item, Previous(), sleep=lambda _: None, wait_seconds=0)
        self.assertEqual(result["reasons"], [])
        self.assertEqual(result["status"], "PASS")

    def test_missing_traces_fail_after_the_wait(self):
        item = {"id": "i", "kind": "incident", "incident": "INC-06",
                "steps": [ask_step("tok-ana", "Q?"), {"jaeger": {"production_absent": ["Q?"]}}]}
        result = run_item(item, FakeServices(), sleep=lambda _: None, wait_seconds=0)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("0 trace(s) do item no Jaeger, esperado >= 1", result["reasons"])


class RunSuite(unittest.TestCase):
    def test_failed_preflight_marks_every_item_as_error(self):
        services = FakeServices(health_problems=["borda: HTTP 502"])
        items = [{"id": "a", "kind": "golden", "steps": [ask_step("tok-ana", "Q?")]},
                 {"id": "b", "kind": "incident", "incident": "INC-01", "steps": [ask_step("tok-ana", "Q?")]}]
        report = run_suite(items, services)
        self.assertEqual([i["status"] for i in report["items"]], ["ERROR", "ERROR"])
        self.assertEqual(report["items"][0]["reasons"], ["serviço indisponível: borda: HTTP 502"])
        self.assertEqual(report["summary"], {"total": 2, "pass": 0, "fail": 0, "error": 2})
        self.assertEqual(services.log, [])


if __name__ == "__main__":
    unittest.main()
