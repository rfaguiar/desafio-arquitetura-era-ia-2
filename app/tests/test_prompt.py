import os
import unittest
from datetime import datetime
from unittest import mock

from assistant import prompt
from assistant.prompt import MANUAL, build_messages, employee_block

EMPLOYEE = {"name": "Ana Souza", "cpf": "418.273.905-61", "salary": "R$ 4.850,00",
            "vacation_days": 18, "benefits": ["vale-refeição", "plano de saúde"]}


class EmployeeBlockMinimizationTest(unittest.TestCase):
    def test_vacation_question_gets_no_cpf_nor_salary(self):
        block = employee_block(EMPLOYEE, "Quantos dias de férias eu tenho?")
        self.assertIn("Saldo de férias disponível: 18 dias.", block)
        self.assertIn("Benefícios ativos: vale-refeição, plano de saúde.", block)
        self.assertNotIn("418.273.905-61", block)
        self.assertNotIn("4.850,00", block)

    def test_cpf_only_when_asked(self):
        block = employee_block(EMPLOYEE, "Qual o meu CPF?")
        self.assertIn("CPF: 418.273.905-61", block)
        self.assertNotIn("4.850,00", block)

    def test_salary_only_when_asked_with_or_without_accent(self):
        for question in ("Qual o meu salário?", "qual meu SALARIO"):
            block = employee_block(EMPLOYEE, question)
            self.assertIn("Salário: R$ 4.850,00", block)
            self.assertNotIn("418.273.905-61", block)

    def test_build_messages_uses_the_minimized_block(self):
        user = build_messages("estrela", "Quantos dias de férias eu tenho?", [], EMPLOYEE)[1]["content"]
        self.assertIn("18 dias", user)
        self.assertNotIn("418.273.905-61", user)


class StablePrefixTest(unittest.TestCase):
    """INC-04: o cache de prefixo do provider só reaproveita o que é idêntico desde o início."""

    def _system_at(self, instant: datetime) -> str:
        with mock.patch.object(prompt, "datetime") as clock:
            clock.now.return_value = instant
            return prompt.system_prompt()

    def test_calls_at_different_instants_share_the_manual_as_prefix(self):
        first = self._system_at(datetime(2026, 8, 12, 9, 0, 1, tzinfo=prompt.BRT))
        second = self._system_at(datetime(2026, 8, 12, 9, 0, 2, tzinfo=prompt.BRT))
        self.assertNotEqual(first, second)
        self.assertTrue(first.startswith(MANUAL) and second.startswith(MANUAL))
        self.assertGreaterEqual(len(os.path.commonprefix([first, second])), 4096)

    def test_system_still_carries_the_current_date_and_time(self):
        system = self._system_at(datetime(2026, 8, 12, 9, 0, 1, tzinfo=prompt.BRT))
        self.assertTrue(system.endswith("Data e hora atual: 2026-08-12T09:00:01-03:00"))


if __name__ == "__main__":
    unittest.main()
