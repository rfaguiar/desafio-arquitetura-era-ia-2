"""A redação do Collector (otel/collector.yaml), aplicada em Python às amostras.

O teste lê as instruções OTTL `replace_all_patterns` e `replace_pattern` do YAML, desfaz os
escapes (YAML com aspas simples, `$${1}` da expansão de variável, string OTTL com `\\\\`) e aplica a
regex com o módulo `re`. As regexes usadas (`(?i)`, `\\b`, `\\d`, classes) têm a mesma semântica no
RE2 do Collector. A prova no Jaeger fica com o item `inc06-sem-pii-no-jaeger`.
"""

import re
import unittest
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[2] / "otel" / "collector.yaml"
STATEMENT = re.compile(r'(replace_all_patterns|replace_pattern)\((\w[\w.]*), (?:"value", )?"((?:[^"\\]|\\.)*)", '
                       r'"((?:[^"\\]|\\.)*)"\)')


def _ottl_string(text: str) -> str:
    return re.sub(r"\\(.)", r"\1", text)


def load() -> dict[str, list[tuple[str, str, str]]]:
    """Instruções por contexto: [(campo, regex, substituição)]."""
    contexts: dict[str, list] = {}
    anchors: dict[str, list] = {}
    current = None
    collecting = None
    for line in CONFIG.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("- context:"):
            current = contexts.setdefault(stripped.split(":", 1)[1].strip(), [])
            collecting = None
        elif stripped.startswith("statements:") and current is not None:
            ref = stripped.split(":", 1)[1].strip()
            if ref.startswith("*"):
                current.extend(anchors[ref[1:]])
                collecting = None
            else:
                collecting = anchors.setdefault(ref[1:], []) if ref.startswith("&") else None
        elif stripped.startswith("- '") and current is not None:
            yaml_text = stripped[3:-1].replace("''", "'").replace("$$", "$")
            match = STATEMENT.search(yaml_text)
            if match:
                regex = _ottl_string(match.group(3))
                replacement = re.sub(r"\$\{(\d+)\}", r"\\g<\1>", _ottl_string(match.group(4)))
                statement = (match.group(2), regex, replacement)
                current.append(statement)
                if collecting is not None:
                    collecting.append(statement)
        elif stripped and not stripped.startswith(("- '", "#")) and not line.startswith(" " * 10):
            collecting = None
    return contexts


def redact(text: str, context: str = "span", field: str = "attributes") -> str:
    for target, regex, replacement in load().get(context, []):
        if target == field:
            text = re.sub(regex, replacement, text)
    return text


SALARIES = ("4.850,00", "3.200,00", "7.400,00", "5.950,00")


class SpanAttributeRedaction(unittest.TestCase):
    def test_cpf_with_or_without_punctuation(self):
        for sample in ("CPF: 418.273.905-61", "cpf 41827390561"):
            self.assertNotRegex(redact(sample), r"\d{3}\.?\d{3}\.?\d{3}-?\d{2}")

    def test_salary_next_to_the_word(self):
        self.assertNotIn("3.200,00", redact("Salário: R$ 3.200,00"))
        self.assertNotIn("5.950,00", redact("salario 5.950,00"))

    def test_salary_from_the_raw_hr_record(self):
        record = '{"name":"Bruno Alves","cpf":"481.207.395-16","salary":"R$ 7.400,00","vacation_days":12}'
        redacted = redact(record)
        self.assertNotIn("7.400,00", redacted)
        self.assertNotIn("481.207.395-16", redacted)

    def test_salary_called_remuneration(self):
        self.assertNotIn("4.850,00", redact("Remuneração mensal: R$ 4.850,00"))

    def test_benefit_values_stay_visible(self):
        for sample in ("O vale-refeição é de R$ 35,00 por dia útil.",
                       "O auxílio academia é de R$ 80,00 por mês, pago junto com o salário."):
            self.assertEqual(redact(sample), sample)

    def test_span_events_get_the_same_statements(self):
        self.assertEqual(load()["spanevent"], [s for s in load()["span"] if s[0] == "attributes"])


class OtherPlacesRedaction(unittest.TestCase):
    """O que alguém pode capturar por engano fora dos atributos do span."""

    def test_resource_attributes_get_the_same_statements(self):
        self.assertEqual(load().get("resource"), [s for s in load()["span"] if s[0] == "attributes"])

    def test_span_name(self):
        redacted = redact("hr.get_employee 418.273.905-61 salary R$ 7.400,00", field="name")
        self.assertNotIn("418.273.905-61", redacted)
        self.assertNotIn("7.400,00", redacted)

    def test_status_message(self):
        redacted = redact("HTTPStatusError: CPF 418.273.905-61, Salário: R$ 4.850,00", field="status.message")
        self.assertNotIn("418.273.905-61", redacted)
        self.assertNotIn("4.850,00", redacted)


if __name__ == "__main__":
    unittest.main()
