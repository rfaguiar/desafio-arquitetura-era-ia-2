import unittest
from unittest import mock

from tests.support import FakeConnection
from assistant import knowledge

FERIAS = ("ferias", "Férias", "## Prazo\nPeça com 30 dias de antecedência.", "hash-ferias")


class ReindexTest(unittest.TestCase):
    def _reindex(self, documents, indexed):
        conn = FakeConnection({"FROM documents": documents, "FROM chunks": indexed})
        with mock.patch.object(knowledge.db, "connect", return_value=conn), \
                mock.patch.object(knowledge.llm, "embed", side_effect=lambda texts: [[0.1] * 4 for _ in texts]), \
                mock.patch.object(knowledge.cache, "invalidate") as invalidate:
            summary = knowledge.reindex("estrela")
        self.invalidate = invalidate
        return summary, conn

    def test_removed_document_leaves_no_chunks_behind(self):
        summary, conn = self._reindex([FERIAS], [("ferias", "hash-ferias"), ("auxilio-academia", "hash-velho")])
        self.assertEqual(summary["removed"], ["auxilio-academia"])
        deletes = conn.sql("DELETE FROM chunks")
        self.assertEqual(len(deletes), 1)
        self.assertEqual(deletes[0][1], ("estrela", ["auxilio-academia"]))

    def test_changed_document_is_replaced_inside_a_transaction(self):
        summary, conn = self._reindex([FERIAS], [("ferias", "hash-antigo")])
        self.assertEqual(summary["indexed"], ["ferias"])
        statements = [sql.split()[0] for sql, _ in conn.calls if sql.split()[0] in ("BEGIN", "DELETE", "INSERT", "COMMIT")]
        self.assertEqual(statements, ["BEGIN", "DELETE", "INSERT", "COMMIT"])

    def test_reindex_without_changes_is_a_no_op(self):
        summary, conn = self._reindex([FERIAS], [("ferias", "hash-ferias")])
        self.assertEqual((summary["indexed"], summary["removed"], summary["unchanged"]), ([], [], ["ferias"]))
        self.assertEqual(conn.sql("DELETE"), [])
        self.assertEqual(conn.sql("INSERT"), [])
        self.assertFalse(summary["caches_invalidated"])
        self.invalidate.assert_not_called()

    def test_any_change_invalidates_the_tenant_caches(self):
        for indexed in ([("ferias", "hash-antigo")], [("ferias", "hash-ferias"), ("auxilio-academia", "h")]):
            summary, _ = self._reindex([FERIAS], indexed)
            self.assertTrue(summary["caches_invalidated"])
            self.invalidate.assert_called_once_with("estrela")


if __name__ == "__main__":
    unittest.main()
