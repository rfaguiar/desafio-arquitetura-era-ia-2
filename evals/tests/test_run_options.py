"""Opções do evals/run.py usadas pelo CI para conferir o INC-06 em development."""

import unittest

import run
from lib.items import select


def items(*ids):
    return [{"id": i, "kind": "regression", "steps": []} for i in ids]


class Select(unittest.TestCase):
    def test_keeps_the_suite_order(self):
        selected = select(items("a", "b", "c"), ["c", "a"])
        self.assertEqual([i["id"] for i in selected], ["a", "c"])

    def test_unknown_id_is_an_error(self):
        with self.assertRaises(ValueError):
            select(items("a"), ["a", "zz"])

    def test_no_selection_keeps_everything(self):
        self.assertEqual(len(select(items("a", "b"), None)), 2)


class Strict(unittest.TestCase):
    def test_strict_fails_unless_every_item_passes(self):
        self.assertEqual(run.exit_code({"summary": {"total": 2, "pass": 2}}, strict=True), 0)
        self.assertEqual(run.exit_code({"summary": {"total": 2, "pass": 1}}, strict=True), 1)
        self.assertEqual(run.exit_code({"summary": {"total": 0, "pass": 0}}, strict=True), 1)

    def test_without_strict_the_run_only_reports(self):
        self.assertEqual(run.exit_code({"summary": {"total": 2, "pass": 0}}, strict=False), 0)


if __name__ == "__main__":
    unittest.main()
