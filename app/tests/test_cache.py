import unittest
from unittest import mock

from assistant import cache

EMBEDDING = [0.1] * 4


class FakeConnection:
    """Registra o SQL e os parâmetros de cada execute; devolve a linha configurada."""

    def __init__(self, row=None):
        self.row = row
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        self.calls.append((sql, params))
        return self

    def fetchone(self):
        return self.row


class TenantScopedCacheTest(unittest.TestCase):
    def _run(self, fn, *args, row=None):
        conn = FakeConnection(row)
        with mock.patch.object(cache.db, "connect", return_value=conn):
            result = fn(*args)
        return result, conn.calls

    def test_exact_key_depends_on_the_tenant(self):
        question = "Qual o valor do vale-refeição?"
        self.assertNotEqual(cache.exact_key("estrela", question), cache.exact_key("boreal", question))
        self.assertEqual(cache.exact_key("estrela", question), cache.exact_key("estrela", "  qual o VALOR do vale-refeição? "))

    def test_exact_lookup_uses_the_tenant_key(self):
        _, calls = self._run(cache.get_exact, "boreal", "Qual o valor do vale-refeição?")
        self.assertEqual(calls[0][1], (cache.exact_key("boreal", "Qual o valor do vale-refeição?"),))

    def test_exact_store_records_the_tenant(self):
        _, calls = self._run(cache.put_exact, "estrela", "Qual o valor do vale-refeição?", {"answer": "x", "sources": []})
        sql, params = calls[0]
        self.assertIn("tenant_id", sql)
        self.assertIn("estrela", params)

    def test_semantic_lookup_filters_by_tenant(self):
        _, calls = self._run(cache.get_semantic, "boreal", EMBEDDING)
        sql, params = calls[0]
        self.assertIn("WHERE tenant_id = %s", sql)
        self.assertIn("boreal", params)

    def test_semantic_store_records_the_tenant(self):
        _, calls = self._run(cache.put_semantic, "estrela", "pergunta", EMBEDDING, {"answer": "x", "sources": []})
        sql, params = calls[0]
        self.assertIn("tenant_id", sql)
        self.assertEqual(params[0], "estrela")


if __name__ == "__main__":
    unittest.main()
