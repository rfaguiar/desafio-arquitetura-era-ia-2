import json
from contextlib import contextmanager

import httpx

from . import config, telemetry

_client = httpx.Client(
    base_url=config.PROVIDER_BASE_URL,
    headers={"Authorization": f"Bearer {config.PROVIDER_API_KEY}"},
    timeout=20.0,
)

PROVIDER_NAME = "openai"  # o provider-fake fala o protocolo da OpenAI


def _genai_messages(messages: list[dict]) -> str:
    """Mensagens no formato das GenAI semconv, sem escapar acentos."""
    return json.dumps([{"role": m["role"], "parts": [{"type": "text", "content": m["content"]}]}
                       for m in messages], ensure_ascii=False)


@contextmanager
def _genai_span(operation: str, model: str):
    with telemetry.tracer.start_as_current_span(f"{operation} {model}") as span:
        span.set_attributes({"gen_ai.operation.name": operation, "gen_ai.provider.name": PROVIDER_NAME,
                             "gen_ai.request.model": model})
        yield span


def chat(messages: list[dict]) -> tuple[str, dict]:
    """Devolve o texto gerado e o objeto usage do provider."""
    with _genai_span("chat", config.CHAT_MODEL) as span:
        telemetry.set_content(span, "gen_ai.input.messages", lambda: _genai_messages(messages))

        response = _client.post("/chat/completions", json={"model": config.CHAT_MODEL, "messages": messages})
        response.raise_for_status()
        body = response.json()
        text = body["choices"][0]["message"]["content"]
        usage = body.get("usage", {})

        span.set_attributes({
            "gen_ai.response.model": body.get("model", config.CHAT_MODEL),
            "gen_ai.usage.input_tokens": usage.get("prompt_tokens", 0),
            "gen_ai.usage.output_tokens": usage.get("completion_tokens", 0),
            "gen_ai.usage.cache_read.input_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
        })
        telemetry.set_content(span, "gen_ai.output.messages",
                              lambda: _genai_messages([{"role": "assistant", "content": text}]))
        return text, usage


def embed(texts: list[str]) -> list[list[float]]:
    with _genai_span("embeddings", config.EMBEDDING_MODEL) as span:
        response = _client.post("/embeddings", json={"model": config.EMBEDDING_MODEL, "input": texts})
        response.raise_for_status()
        body = response.json()
        span.set_attribute("gen_ai.usage.input_tokens", body.get("usage", {}).get("prompt_tokens", 0))
        data = sorted(body["data"], key=lambda item: item["index"])
        return [item["embedding"] for item in data]
