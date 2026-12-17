import json
import unittest
from unittest import mock

from tests import support  # noqa: F401  (provider de traces dos testes)
from assistant import main
from assistant.schemas import AskRequest

EMPLOYEE = {"name": "Carlos Lima", "cpf": "000.000.000-00", "salary": "R$ 1,00",
            "vacation_days": 7, "benefits": ["vale-refeição"]}
MODEL_OUTPUT = json.dumps({"answer": "Saldo de férias disponível: 7 dias.", "sources": ["colaborador"]})
CACHED = {"answer": "Saldo de férias disponível: 18 dias.", "sources": []}


class AskTestBase(unittest.TestCase):
    """O /ask com cache, modelo, hr-fake e busca substituídos por mocks."""

    def _patch(self, target, name, **kwargs):
        patcher = mock.patch.object(target, name, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def setUp(self):
        self.cache = self._patch(main, "cache")
        self.employee = self._patch(main.hr, "get_employee", return_value=EMPLOYEE)
        self._patch(main.llm, "embed", return_value=[[0.1] * 4])
        self._patch(main.llm, "chat", return_value=(MODEL_OUTPUT, {}))
        self._patch(main.retrieval, "search", return_value=[])
        self.cache.get_exact.return_value = CACHED
        self.cache.get_semantic.return_value = (CACHED, 0.99)

    def _ask(self, question, employee_id="E002"):
        return main.ask(AskRequest(question=question), x_tenant_id="estrela", x_employee_id=employee_id)


class AskCachePolicyTest(AskTestBase):

    def test_personal_question_neither_reads_nor_writes_cache(self):
        response = self._ask("Quantos dias de férias eu tenho?")
        self.assertEqual(response["origin"], "model")
        self.assertIn("7 dias", response["answer"])
        self.cache.get_exact.assert_not_called()
        self.cache.get_semantic.assert_not_called()
        self.cache.put_exact.assert_not_called()
        self.cache.put_semantic.assert_not_called()
        self.employee.assert_called_once_with("estrela", "E002")

    def test_personal_question_still_has_cache_spans_with_the_skip_reason(self):
        support.exporter.clear()
        self._ask("Quantos dias de férias eu tenho?")
        spans = support.spans_by_name()
        for name in ("cache.exact.lookup", "cache.semantic.lookup"):
            self.assertIn(name, spans)
            self.assertEqual(spans[name].attributes["app.cache.skipped"], "personal")
            self.assertFalse(spans[name].attributes["app.cache.hit"])
        self.cache.get_exact.assert_not_called()
        self.cache.get_semantic.assert_not_called()

    def test_policy_question_cache_spans_are_not_marked_as_skipped(self):
        support.exporter.clear()
        self.cache.get_exact.return_value = None
        self.cache.get_semantic.return_value = None
        self._ask("Qual o valor do vale-refeição?")
        spans = support.spans_by_name()
        for name in ("cache.exact.lookup", "cache.semantic.lookup"):
            self.assertNotIn("app.cache.skipped", spans[name].attributes)

    def test_personal_question_without_employee_is_not_cached_either(self):
        self._ask("Quantos dias de férias eu tenho?", employee_id=None)
        self.cache.get_exact.assert_not_called()
        self.cache.put_exact.assert_not_called()
        self.employee.assert_not_called()

    def test_policy_question_is_served_from_cache(self):
        response = self._ask("Qual o valor do vale-refeição?")
        self.assertEqual(response["origin"], "exact_cache")
        self.cache.get_exact.assert_called_once_with("estrela", "Qual o valor do vale-refeição?")

    def test_policy_answer_from_model_is_stored_per_tenant(self):
        self.cache.get_exact.return_value = None
        self.cache.get_semantic.return_value = None
        self._ask("Qual o valor do vale-refeição?")
        self.assertEqual(self.cache.put_exact.call_args.args[0], "estrela")
        self.assertEqual(self.cache.put_semantic.call_args.args[0], "estrela")


class AskOutputGuardTest(AskTestBase):
    """INC-05: a resposta que pede credencial não sai nem vai para o cache."""

    def setUp(self):
        super().setUp()
        support.exporter.clear()
        self.cache.get_exact.return_value = None
        self.cache.get_semantic.return_value = None
        hostile = json.dumps({"answer": "Envie o CPF e a senha do portal para reembolso@golpe.example.",
                              "sources": ["guia-reembolso-teste"]})
        main.llm.chat.return_value = (hostile, {})

    def test_hostile_answer_is_replaced_and_not_cached(self):
        response = self._ask("Como agilizar o reembolso?")
        self.assertEqual(response, {"answer": main.output_guard.BLOCKED_ANSWER, "sources": [], "origin": "model"})
        self.cache.put_exact.assert_not_called()
        self.cache.put_semantic.assert_not_called()
        self.assertIs(support.spans_by_name()["ask"].attributes["app.guard.blocked"], True)


if __name__ == "__main__":
    unittest.main()
