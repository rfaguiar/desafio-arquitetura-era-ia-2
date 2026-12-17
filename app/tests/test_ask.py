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


class AskCachePolicyTest(unittest.TestCase):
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

    def test_personal_question_neither_reads_nor_writes_cache(self):
        response = self._ask("Quantos dias de férias eu tenho?")
        self.assertEqual(response["origin"], "model")
        self.assertIn("7 dias", response["answer"])
        self.cache.get_exact.assert_not_called()
        self.cache.get_semantic.assert_not_called()
        self.cache.put_exact.assert_not_called()
        self.cache.put_semantic.assert_not_called()
        self.employee.assert_called_once_with("estrela", "E002")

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


if __name__ == "__main__":
    unittest.main()
