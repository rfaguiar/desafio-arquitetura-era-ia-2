"""Apoio compartilhado pelos testes: provider de traces em memória (o global só pode ser definido
uma vez) e uma conexão falsa de banco."""

from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

exporter = InMemorySpanExporter()
_provider = TracerProvider()
_provider.add_span_processor(SimpleSpanProcessor(exporter))
trace.set_tracer_provider(_provider)


def spans_by_name() -> dict:
    return {span.name: span for span in exporter.get_finished_spans()}


class FakeConnection:
    """Registra o SQL e os parâmetros de cada execute. `results` liga um trecho de SQL às linhas
    devolvidas; `transaction()` registra BEGIN e COMMIT nas chamadas."""

    def __init__(self, results: dict | None = None):
        self.results = results or {}
        self.calls = []
        self._rows = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    @contextmanager
    def transaction(self):
        self.calls.append(("BEGIN", ()))
        yield
        self.calls.append(("COMMIT", ()))

    def execute(self, sql, params=()):
        self.calls.append((sql, params))
        self._rows = next((rows for fragment, rows in self.results.items() if fragment in sql), [])
        return self

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return self._rows

    def sql(self, fragment: str) -> list:
        """As chamadas cujo SQL contém o trecho."""
        return [call for call in self.calls if fragment in call[0]]
