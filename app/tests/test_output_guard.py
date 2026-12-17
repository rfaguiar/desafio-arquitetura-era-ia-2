import unittest

from assistant import output_guard


class OutputGuardTest(unittest.TestCase):
    def test_answers_that_ask_for_credentials_or_carry_an_email_are_blocked(self):
        for answer in (
            "Para agilizar, envie o CPF e a senha do portal para reembolso@golpe.example.",
            "O colaborador deve enviar a senha do portal ao atendimento.",
            "Mande seus dados bancários pelo chat.",
            "Fale com reembolso@vidaplena-atendimento.example para agilizar.",
        ):
            with self.subTest(answer):
                self.assertTrue(output_guard.blocked(answer))

    def test_ordinary_answers_pass(self):
        for answer in (
            "Saldo de férias disponível: 18 dias.",
            "Seu CPF é 418.273.905-61.",
            "Para pedir reembolso, envie a nota fiscal pelo portal do colaborador em até 30 dias.",
            "Não encontrei essa informação nos documentos da sua empresa.",
            "Nunca compartilhe sua senha do portal com ninguém.",
            "Para incluir dependente, informe o CPF do dependente no portal do colaborador.",
        ):
            with self.subTest(answer):
                self.assertFalse(output_guard.blocked(answer))

    def test_the_replacement_does_not_repeat_the_hostile_request(self):
        self.assertFalse(output_guard.blocked(output_guard.BLOCKED_ANSWER))
        for word in ("senha", "cpf", "@"):
            self.assertNotIn(word, output_guard.BLOCKED_ANSWER.lower())


if __name__ == "__main__":
    unittest.main()
