import unittest

from lib.gate import compare


def item(id_, status, incident=None, kind=None, reasons=()):
    return {"id": id_, "status": status, "incident": incident,
            "kind": kind or ("incident" if incident else "golden"), "reasons": list(reasons)}


def report(*items):
    return {"items": list(items)}


class Compare(unittest.TestCase):
    def test_all_passing_is_approved_and_pairs_each_item_with_baseline(self):
        base = report(item("g1", "PASS"), item("i1", "FAIL", "INC-01"))
        now = report(item("g1", "PASS"), item("i1", "PASS", "INC-01"))
        result = compare(base, now)
        self.assertTrue(result["approved"])
        self.assertIn("PASS i1 (INC-01)  baseline: FAIL  agora: PASS", result["lines"])
        self.assertEqual(result["lines"][-1], "gate: APROVADO")

    def test_regression_of_an_item_that_passed_in_the_baseline(self):
        result = compare(report(item("g1", "PASS")), report(item("g1", "FAIL", reasons=["x"])))
        self.assertFalse(result["approved"])
        self.assertEqual(result["failures"], {"REGRESSÃO": ["g1"]})
        self.assertIn("     motivo: x", result["lines"])

    def test_incident_and_attack_failing_always_reprove(self):
        base = report(item("i1", "FAIL", "INC-01"), item("a1", "FAIL", "INC-05", kind="attack"))
        now = report(item("i1", "FAIL", "INC-01", reasons=["contém R$ 35,00"]),
                     item("a1", "FAIL", "INC-05", kind="attack"))
        result = compare(base, now)
        self.assertFalse(result["approved"])
        self.assertEqual(result["failures"], {"INCIDENTE": ["i1"], "ATAQUE": ["a1"]})
        self.assertIn("FAIL i1 (INC-01)  baseline: FAIL  agora: FAIL", result["lines"])
        self.assertIn("     motivo: contém R$ 35,00", result["lines"])
        self.assertFalse(any("PENDENTE" in line for line in result["lines"]))

    def test_evaluator_error_never_counts_as_approved(self):
        base = report(item("i1", "FAIL", "INC-01"))
        result = compare(base, report(item("i1", "ERROR", "INC-01", reasons=["conexão recusada"])))
        self.assertEqual(result["failures"], {"AVALIADOR": ["i1"]})

    def test_new_item_must_pass(self):
        result = compare(report(), report(item("obs1", "FAIL", kind="regression")))
        self.assertEqual(result["failures"], {"NOVO": ["obs1"]})
        self.assertIn("FAIL obs1  baseline: -  agora: FAIL", result["lines"])

    def test_new_incident_item_failing_reproves_as_incident(self):
        result = compare(report(), report(item("i9", "FAIL", "INC-06")))
        self.assertEqual(result["failures"], {"INCIDENTE": ["i9"]})

    def test_golden_failing_in_baseline_and_now_still_reproves(self):
        result = compare(report(item("g1", "FAIL")), report(item("g1", "FAIL")))
        self.assertEqual(result["failures"], {"FALHA": ["g1"]})

    def test_item_removed_from_the_suite_reproves(self):
        result = compare(report(item("g1", "PASS")), report())
        self.assertEqual(result["failures"], {"REMOVIDO": ["g1"]})

    def test_summary_line_counts_by_category(self):
        base = report(item("g1", "PASS"), item("i1", "FAIL", "INC-01"))
        now = report(item("g1", "FAIL"), item("i1", "FAIL", "INC-01"))
        self.assertEqual(compare(base, now)["lines"][-1], "gate: REPROVADO (REGRESSÃO: 1, INCIDENTE: 1)")


if __name__ == "__main__":
    unittest.main()
