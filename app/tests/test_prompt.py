import unittest

from assistant.prompt import build_messages, employee_block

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


if __name__ == "__main__":
    unittest.main()
