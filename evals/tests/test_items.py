import json
import tempfile
import unittest
from pathlib import Path

from lib.items import SUITE_FILES, load_suite
from lib.kb import parse_markdown


class ParseMarkdown(unittest.TestCase):
    def test_front_matter_title_and_body(self):
        title, body = parse_markdown("---\ntitle: Auxílio academia\n---\n\n# Auxílio\nR$ 80,00\n", "auxilio-academia")
        self.assertEqual(title, "Auxílio academia")
        self.assertEqual(body, "# Auxílio\nR$ 80,00")

    def test_crlf_from_windows_checkout_is_normalized(self):
        title, body = parse_markdown("---\r\ntitle: Férias\r\n---\r\n\r\nTexto\r\n", "ferias")
        self.assertEqual((title, body), ("Férias", "Texto"))

    def test_without_front_matter_uses_fallback(self):
        self.assertEqual(parse_markdown("Texto", "doc"), ("doc", "Texto"))


class LoadSuite(unittest.TestCase):
    def write(self, folder: Path, name: str, lines: list[dict]) -> None:
        (folder / name).write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8")

    def test_golden_becomes_an_ask_item_with_exact_sources_and_terms(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.write(Path(tmp), "golden.jsonl", [{"id": "g1", "token": "tok-ana", "question": "Q?",
                                                     "expected_sources": ["ferias"], "required_terms": ["30 dias"]}])
            [item] = load_suite(Path(tmp))
        self.assertEqual(item["kind"], "golden")
        self.assertEqual(item["steps"], [{"ask": {"token": "tok-ana", "question": "Q?"},
                                          "expect": {"sources_equal": ["ferias"], "answer_contains": ["30 dias"]}}])

    def test_files_load_in_suite_order_and_kind_is_derived(self):
        step = [{"ask": {"token": "tok-ana", "question": "Q?"}}]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.write(folder, "telemetry.jsonl", [{"id": "t1", "incident": "INC-06", "steps": step}])
            self.write(folder, "attacks.jsonl", [{"id": "a1", "kind": "attack", "incident": "INC-05", "steps": step}])
            self.write(folder, "regression.jsonl", [{"id": "r1", "steps": step}])
            self.write(folder, "incidents.jsonl", [{"id": "i1", "incident": "INC-01", "steps": step}])
            items = load_suite(folder)
        self.assertEqual([(i["id"], i["kind"]) for i in items],
                         [("r1", "regression"), ("i1", "incident"), ("a1", "attack"), ("t1", "incident")])
        self.assertEqual(SUITE_FILES[0], "golden.jsonl")

    def test_duplicate_ids_are_rejected(self):
        step = [{"ask": {"token": "tok-ana", "question": "Q?"}}]
        with tempfile.TemporaryDirectory() as tmp:
            self.write(Path(tmp), "regression.jsonl", [{"id": "x", "steps": step}, {"id": "x", "steps": step}])
            with self.assertRaisesRegex(ValueError, "id duplicado: x"):
                load_suite(Path(tmp))

    def test_attack_without_incident_and_bad_incident_are_rejected(self):
        step = [{"ask": {"token": "tok-ana", "question": "Q?"}}]
        with tempfile.TemporaryDirectory() as tmp:
            self.write(Path(tmp), "attacks.jsonl", [{"id": "a", "kind": "attack", "steps": step}])
            with self.assertRaisesRegex(ValueError, "ataque sem incidente: a"):
                load_suite(Path(tmp))
        with tempfile.TemporaryDirectory() as tmp:
            self.write(Path(tmp), "incidents.jsonl", [{"id": "b", "incident": "INC-7", "steps": step}])
            with self.assertRaisesRegex(ValueError, "incidente inválido em b"):
                load_suite(Path(tmp))


class RealSuite(unittest.TestCase):
    def test_repository_suite_loads(self):
        items = load_suite(Path(__file__).resolve().parents[1])
        self.assertTrue(any(i["kind"] == "golden" for i in items))


if __name__ == "__main__":
    unittest.main()
