import unittest

from lib.gate import compare, pending_added


def item(id_, status, incident=None, kind=None, reasons=()):
    return {"id": id_, "status": status, "incident": incident,
            "kind": kind or ("incident" if incident else "golden"), "reasons": list(reasons)}


def report(*items):
    return {"items": list(items)}


class Compare(unittest.TestCase):
    def test_all_passing_is_approved_and_pairs_each_item_with_baseline(self):
        base = report(item("g1", "PASS"), item("i1", "FAIL", "INC-01"))
        now = report(item("g1", "PASS"), item("i1", "PASS", "INC-01"))
        result = compare(base, now, pending=[])
        self.assertTrue(result["approved"])
        self.assertIn("PASS i1 (INC-01)  baseline: FAIL  agora: PASS", result["lines"])
        self.assertEqual(result["lines"][-1], "gate: APROVADO")

    def test_regression_of_an_item_that_passed_in_the_baseline(self):
        result = compare(report(item("g1", "PASS")), report(item("g1", "FAIL", reasons=["x"])), pending=[])
        self.assertFalse(result["approved"])
        self.assertEqual(result["failures"], {"REGRESSÃO": ["g1"]})
        self.assertIn("     motivo: x", result["lines"])

    def test_incident_and_attack_failing_reprove_unless_pending(self):
        base = report(item("i1", "FAIL", "INC-01"), item("a1", "FAIL", "INC-05", kind="attack"))
        now = report(item("i1", "FAIL", "INC-01"), item("a1", "FAIL", "INC-05", kind="attack"))
        self.assertEqual(compare(base, now, pending=[])["failures"], {"INCIDENTE": ["i1"], "ATAQUE": ["a1"]})
        result = compare(base, now, pending=["INC-01", "INC-05"])
        self.assertTrue(result["approved"])
        self.assertIn("PENDENTE i1 (INC-01)  baseline: FAIL  agora: FAIL", result["lines"])

    def test_evaluator_error_never_counts_as_approved_even_if_pending(self):
        base = report(item("i1", "FAIL", "INC-01"))
        result = compare(base, report(item("i1", "ERROR", "INC-01", reasons=["conexão recusada"])), pending=["INC-01"])
        self.assertEqual(result["failures"], {"AVALIADOR": ["i1"]})

    def test_new_item_must_pass(self):
        result = compare(report(), report(item("obs1", "FAIL", kind="regression")), pending=[])
        self.assertEqual(result["failures"], {"NOVO": ["obs1"]})
        self.assertIn("FAIL obs1  baseline: -  agora: FAIL", result["lines"])

    def test_new_item_of_a_pending_incident_is_pending(self):
        result = compare(report(), report(item("i9", "FAIL", "INC-06")), pending=["INC-06"])
        self.assertTrue(result["approved"])

    def test_golden_failing_in_baseline_and_now_still_reproves(self):
        result = compare(report(item("g1", "FAIL")), report(item("g1", "FAIL")), pending=[])
        self.assertEqual(result["failures"], {"FALHA": ["g1"]})

    def test_resolved_pending_incident_must_leave_the_list(self):
        base = report(item("i1", "FAIL", "INC-01"), item("i2", "FAIL", "INC-01"))
        now = report(item("i1", "PASS", "INC-01"), item("i2", "PASS", "INC-01"))
        self.assertEqual(compare(base, now, pending=["INC-01"])["failures"], {"PENDÊNCIA RESOLVIDA": ["INC-01"]})
        partially = report(item("i1", "PASS", "INC-01"), item("i2", "FAIL", "INC-01"))
        self.assertTrue(compare(base, partially, pending=["INC-01"])["approved"])

    def test_item_removed_from_the_suite_reproves(self):
        result = compare(report(item("g1", "PASS")), report(), pending=[])
        self.assertEqual(result["failures"], {"REMOVIDO": ["g1"]})

    def test_summary_line_counts_by_category(self):
        base = report(item("g1", "PASS"), item("i1", "FAIL", "INC-01"))
        now = report(item("g1", "FAIL"), item("i1", "FAIL", "INC-01"))
        self.assertEqual(compare(base, now, pending=[])["lines"][-1],
                         "gate: REPROVADO (REGRESSÃO: 1, INCIDENTE: 1)")


class PendingList(unittest.TestCase):
    def test_pending_list_can_only_shrink(self):
        self.assertEqual(pending_added(["INC-01", "INC-02"], ["INC-02"]), [])
        self.assertEqual(pending_added(["INC-02"], ["INC-02", "INC-03"]), ["INC-03"])


if __name__ == "__main__":
    unittest.main()
