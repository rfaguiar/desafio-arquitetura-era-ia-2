"""HTTP com a biblioteca padrão. Falha de rede, timeout ou 5xx é erro de avaliador, não reprovação."""

import json
import socket
import urllib.error
import urllib.request


class EvaluatorError(Exception):
    """O avaliador não conseguiu executar: o item vira ERROR, nunca PASS."""


def request(method: str, url: str, body: dict | None = None, token: str | None = None,
            timeout: float = 30.0) -> tuple[int, str]:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status, text = resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        status, text = exc.code, exc.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, socket.timeout, ConnectionError, TimeoutError) as exc:
        raise EvaluatorError(f"{method} {url}: {getattr(exc, 'reason', exc)}") from exc
    if status >= 500:
        raise EvaluatorError(f"{method} {url}: HTTP {status} {text[:200]}")
    return status, text


def request_json(method: str, url: str, body: dict | None = None, token: str | None = None,
                 timeout: float = 30.0) -> tuple[int, object]:
    status, text = request(method, url, body, token, timeout)
    try:
        return status, json.loads(text) if text else None
    except json.JSONDecodeError as exc:
        raise EvaluatorError(f"{method} {url}: resposta não é JSON: {text[:200]}") from exc
