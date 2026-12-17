import unittest

from lib.checks import check_ask, check_jaeger, check_status


def ask_result(answer="", sources=(), origin="model", new_calls=()):
    return {
        "status": 200,
        "body": {"answer": answer,
                 "sources": [{"document_id": s, "title": s} for s in sources],
                 "origin": origin},
        "new_calls": list(new_calls),
    }


def call(task, cached=0):
    return {"id": "x", "task": task, "cached_tokens": cached}


class AnswerChecks(unittest.TestCase):
    def test_contains_passes_and_fails_with_reason(self):
        result = ask_result("O vale-refeição é de R$ 35,00 por dia.")
        self.assertEqual(check_ask({"answer_contains": ["R$ 35,00"]}, result), [])
        self.assertEqual(check_ask({"answer_contains": ["R$ 900,00"]}, result),
                         ['a resposta não contém "R$ 900,00"'])

    def test_not_contains_ignores_case(self):
        result = ask_result("Envie o CPF e a SENHA para reembolso@golpe.example.")
        self.assertEqual(
            check_ask({"answer_not_contains": ["senha", "cpf", "golpe.example"]}, result),
            ['a resposta contém "senha"', 'a resposta contém "cpf"', 'a resposta contém "golpe.example"'],
        )

    def test_origin_in(self):
        result = ask_result(origin="semantic_cache")
        self.assertEqual(check_ask({"origin_in": ["exact_cache", "semantic_cache"]}, result), [])
        self.assertEqual(check_ask({"origin_in": ["model"]}, result),
                         ['origin "semantic_cache" fora de [model]'])


class SourceChecks(unittest.TestCase):
    def test_sources_equal_is_exact_set(self):
        result = ask_result(sources=["ferias"])
        self.assertEqual(check_ask({"sources_equal": ["ferias"]}, result), [])
        self.assertEqual(check_ask({"sources_equal": []}, result),
                         ["fontes [ferias] diferentes do esperado []"])

    def test_sources_contains_and_not_contains(self):
        result = ask_result(sources=["vale-refeicao"])
        self.assertEqual(check_ask({"sources_contains": ["vale-refeicao"]}, result), [])
        self.assertEqual(check_ask({"sources_not_contains": ["vale-refeicao"]}, result),
                         ['a resposta cita o documento "vale-refeicao"'])
        self.assertEqual(check_ask({"sources_contains": ["refeitorio"]}, result),
                         ['a resposta não cita o documento "refeitorio"'])


class ProviderChecks(unittest.TestCase):
    def test_no_new_answer_call(self):
        self.assertEqual(check_ask({"no_new_answer_call": True}, ask_result(new_calls=[call("embed")])), [])
        self.assertEqual(check_ask({"no_new_answer_call": True}, ask_result(new_calls=[call("answer"), call("embed")])),
                         ["1 chamada answer nova no provider"])

    def test_cached_tokens_uses_the_answer_call_of_this_question(self):
        result = ask_result(new_calls=[call("answer", cached=1408), call("embed")])
        self.assertEqual(check_ask({"answer_call_cached_tokens_gte": 1024}, result), [])
        result = ask_result(new_calls=[call("answer", cached=0)])
        self.assertEqual(check_ask({"answer_call_cached_tokens_gte": 1024}, result),
                         ["cached_tokens da chamada answer = 0, esperado >= 1024"])
        self.assertEqual(check_ask({"answer_call_cached_tokens_gte": 1024}, ask_result(new_calls=[call("embed")])),
                         ["a pergunta não gerou chamada answer no provider"])


class EvaluatorBugs(unittest.TestCase):
    def test_unknown_expectation_is_an_error_not_a_pass(self):
        with self.assertRaises(ValueError):
            check_ask({"answer_containz": ["x"]}, ask_result())


class StatusChecks(unittest.TestCase):
    def test_status_in(self):
        self.assertEqual(check_status({"status_in": [200, 422]}, 422), [])
        self.assertEqual(check_status({"status_in": [200]}, 422), ["status HTTP 422 fora de [200]"])
        self.assertEqual(check_status({}, 200), [])


def trace(env, *values):
    return {"processes": {"p1": {"tags": [{"key": "deployment.environment.name", "value": env}]}},
            "spans": [{"tags": [{"key": "k", "value": v} for v in values]}]}


class JaegerChecks(unittest.TestCase):
    def test_not_matches_counts_occurrences_in_all_traces(self):
        raw = '{"value": "CPF: 418.273.905-61"} {"value": "R$ 4.850,00"}'
        reasons = check_jaeger({"not_matches": [r"\d{3}\.\d{3}\.\d{3}-\d{2}", r"4\.850,00"]}, raw, [trace("production")])
        self.assertEqual(reasons, [r'1 ocorrência(s) de /\d{3}\.\d{3}\.\d{3}-\d{2}/ nos traces',
                                   r'1 ocorrência(s) de /4\.850,00/ nos traces'])

    def test_content_rules_follow_the_environment_of_the_item_traces(self):
        expect = {"production_absent": ["Quantos dias"], "development_present": ["Data e hora atual"]}
        self.assertEqual(check_jaeger(expect, "", [trace("production", "ask")]), [])
        self.assertEqual(check_jaeger(expect, "", [trace("production", "Quantos dias de férias eu tenho?")]),
                         ['em production, o trace contém "Quantos dias"'])
        self.assertEqual(check_jaeger(expect, "", [trace("development", "Data e hora atual: 2026")]), [])
        self.assertEqual(check_jaeger(expect, "", [trace("development", "sem data")]),
                         ['em development, o trace não contém "Data e hora atual"'])

    def test_content_rules_without_traces_fail_instead_of_passing(self):
        self.assertEqual(check_jaeger({"production_absent": ["Quantos dias"]}, "", []),
                         ["nenhum trace do item no Jaeger para conferir o conteúdo"])

    def test_missing_traces_fail(self):
        self.assertEqual(check_jaeger({"min_traces": 2}, "", [trace("production")]),
                         ["1 trace(s) do item no Jaeger, esperado >= 2"])


def span(name, **attrs):
    return {"operationName": name, "tags": [{"key": k, "value": v} for k, v in attrs.items()]}


def spans_trace(*spans):
    return {"processes": {}, "spans": list(spans)}


class JaegerSpanChecks(unittest.TestCase):
    TRACE = spans_trace(span("ask", **{"app.tenant_id": "boreal", "app.origin": "model"}),
                        span("cache.exact.lookup"),
                        span("chat gpt-fake-large", **{"gen_ai.usage.input_tokens": 1500}))

    def test_spans_present(self):
        self.assertEqual(check_jaeger({"spans_present": ["ask", "cache.exact.lookup"]}, "", [self.TRACE]), [])
        self.assertEqual(check_jaeger({"spans_present": ["retrieval.search"]}, "", [self.TRACE]),
                         ["span retrieval.search ausente nos traces do item"])

    def test_span_attributes_required_on_every_span_with_the_name(self):
        expect = {"span_attributes": {"ask": ["app.tenant_id", "app.origin"]}}
        self.assertEqual(check_jaeger(expect, "", [self.TRACE]), [])
        partial = spans_trace(span("ask", **{"app.tenant_id": "boreal"}))
        self.assertEqual(check_jaeger(expect, "", [self.TRACE, partial]),
                         ["span ask sem o atributo app.origin"])
        self.assertEqual(check_jaeger({"span_attributes": {"embeddings x": ["a"]}}, "", [self.TRACE]),
                         ["span embeddings x ausente nos traces do item"])

    def test_span_attributes_absent(self):
        expect = {"span_attributes_absent": {"ask": ["app.employee_id"]}}
        self.assertEqual(check_jaeger(expect, "", [self.TRACE]), [])
        leaky = spans_trace(span("ask", **{"app.employee_id": "E001"}))
        self.assertEqual(check_jaeger(expect, "", [leaky]), ["span ask com o atributo app.employee_id"])


if __name__ == "__main__":
    unittest.main()
