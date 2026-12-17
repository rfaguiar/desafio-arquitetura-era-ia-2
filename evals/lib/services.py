"""Acesso aos serviços do compose: a borda (perguntas e publicações) e os instrumentos de prova."""

import json
import os
import time
import urllib.parse

from .http import EvaluatorError, request, request_json

SERVICE_NAME = "vereda-assistant"


class Services:
    def __init__(self):
        self.edge = os.environ.get("EVAL_EDGE_URL", "http://localhost:8000")
        self.provider = os.environ.get("EVAL_PROVIDER_URL", "http://localhost:8090")
        self.hr = os.environ.get("EVAL_HR_URL", "http://localhost:8091")
        self.jaeger = os.environ.get("EVAL_JAEGER_URL", "http://localhost:16686")

    def endpoints(self) -> dict:
        return {"edge": self.edge, "provider": self.provider, "hr": self.hr, "jaeger": self.jaeger}

    def health(self) -> list[str]:
        """Problemas encontrados no preflight; lista vazia quando tudo responde."""
        checks = {"borda/app": f"{self.edge}/health", "provider-fake": f"{self.provider}/health",
                  "hr-fake": f"{self.hr}/health", "jaeger": f"{self.jaeger}/api/services"}
        problems = []
        for name, url in checks.items():
            try:
                status, _ = request("GET", url, timeout=5)
                if status != 200:
                    problems.append(f"{name}: HTTP {status}")
            except EvaluatorError as exc:
                problems.append(f"{name}: {exc}")
        return problems

    # Borda
    def ask(self, token: str, question: str) -> tuple[int, dict]:
        status, body = request_json("POST", f"{self.edge}/ask", {"question": question}, token)
        return status, body if isinstance(body, dict) else {}

    def publish(self, token: str, doc_id: str, title: str, content: str) -> int:
        status, _ = request("POST", f"{self.edge}/admin/documents",
                            {"doc_id": doc_id, "title": title, "content": content}, token)
        return status

    def delete(self, token: str, doc_id: str) -> int:
        status, _ = request("DELETE", f"{self.edge}/admin/documents/{doc_id}", token=token)
        return status

    # provider-fake
    def latest_call_id(self) -> str | None:
        _, calls = request_json("GET", f"{self.provider}/admin/calls?last=1")
        return calls[0]["id"] if calls else None

    def calls_since(self, marker: str | None) -> list[dict]:
        _, calls = request_json("GET", f"{self.provider}/admin/calls?last=200")
        new = []
        for call in calls or []:
            if call["id"] == marker:
                break
            new.append(call)
        return new

    def reset_provider(self) -> None:
        request("POST", f"{self.provider}/admin/reset")

    # hr-fake
    def reset_hr(self) -> None:
        request("POST", f"{self.hr}/admin/reset")

    def patch_hr(self, tenant: str, employee: str, body: dict) -> int:
        status, _ = request("PATCH", f"{self.hr}/admin/tenants/{tenant}/employees/{employee}", body)
        return status

    # Jaeger
    def traces(self, start_us: int | None = None) -> tuple[str, list[dict]]:
        params = {"service": SERVICE_NAME, "limit": "500"}
        if start_us is not None:
            params.update(start=str(start_us), end=str(int(time.time() * 1e6) + 60_000_000))
        status, raw = request("GET", f"{self.jaeger}/api/traces?{urllib.parse.urlencode(params)}")
        if status != 200:
            raise EvaluatorError(f"Jaeger respondeu HTTP {status}")
        try:
            return raw, (json.loads(raw).get("data") or [])
        except json.JSONDecodeError as exc:
            raise EvaluatorError(f"Jaeger devolveu resposta que não é JSON: {raw[:200]}") from exc
