import json
import unittest
from unittest import mock

import httpx

from tests import support
from assistant import config, llm

MESSAGES = [{"role": "system", "content": "Data e hora atual: agora"},
            {"role": "user", "content": "QUESTION: Quantos dias de férias eu tenho?"}]


def fake_provider(request: httpx.Request) -> httpx.Response:
    if request.url.path.endswith("/chat/completions"):
        return httpx.Response(200, json={
            "model": "gpt-fake-large",
            "choices": [{"message": {"role": "assistant", "content": '{"answer": "18 dias"}'}}],
            "usage": {"prompt_tokens": 1500, "completion_tokens": 20, "total_tokens": 1520,
                      "prompt_tokens_details": {"cached_tokens": 1408}},
        })
    return httpx.Response(200, json={"model": "text-embedding-fake",
                                     "data": [{"index": 0, "embedding": [0.1, 0.2]}],
                                     "usage": {"prompt_tokens": 7, "total_tokens": 7}})


class LlmSpansTest(unittest.TestCase):
    def setUp(self):
        support.exporter.clear()
        client = httpx.Client(base_url="http://provider", transport=httpx.MockTransport(fake_provider))
        patcher = mock.patch.object(llm, "_client", client)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _chat(self, capture: bool) -> dict:
        with mock.patch.object(config, "CAPTURE_CONTENT", capture):
            text, _ = llm.chat(MESSAGES)
        self.assertEqual(text, '{"answer": "18 dias"}')
        return dict(support.spans_by_name()[f"chat {config.CHAT_MODEL}"].attributes)

    def test_chat_span_follows_genai_semconv(self):
        attrs = self._chat(capture=False)
        self.assertEqual(attrs["gen_ai.operation.name"], "chat")
        self.assertEqual(attrs["gen_ai.provider.name"], "openai")
        self.assertEqual(attrs["gen_ai.request.model"], config.CHAT_MODEL)
        self.assertEqual(attrs["gen_ai.response.model"], "gpt-fake-large")
        self.assertEqual(attrs["gen_ai.usage.input_tokens"], 1500)
        self.assertEqual(attrs["gen_ai.usage.output_tokens"], 20)
        self.assertEqual(attrs["gen_ai.usage.cache_read.input_tokens"], 1408)

    def test_chat_messages_only_in_development(self):
        self.assertNotIn("gen_ai.input.messages", self._chat(capture=False))
        self.assertNotIn("gen_ai.output.messages", self._chat(capture=False))

        attrs = self._chat(capture=True)
        sent = json.loads(attrs["gen_ai.input.messages"])
        self.assertEqual(sent[0]["role"], "system")
        self.assertIn("Data e hora atual", attrs["gen_ai.input.messages"])
        self.assertIn("férias", attrs["gen_ai.input.messages"])  # sem escapar acentos
        self.assertIn("18 dias", attrs["gen_ai.output.messages"])

    def test_embeddings_span(self):
        self.assertEqual(llm.embed(["férias"]), [[0.1, 0.2]])
        attrs = dict(support.spans_by_name()[f"embeddings {config.EMBEDDING_MODEL}"].attributes)
        self.assertEqual(attrs["gen_ai.operation.name"], "embeddings")
        self.assertEqual(attrs["gen_ai.request.model"], config.EMBEDDING_MODEL)
        self.assertEqual(attrs["gen_ai.usage.input_tokens"], 7)


if __name__ == "__main__":
    unittest.main()
