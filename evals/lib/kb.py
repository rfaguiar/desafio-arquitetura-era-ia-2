"""Leitura da base de conhecimento original (app/knowledge_base, somente leitura) para restaurar documentos."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE_BASE = REPO_ROOT / "app" / "knowledge_base"


def parse_markdown(text: str, fallback_title: str) -> tuple[str, str]:
    """Mesma regra de app/assistant/knowledge.parse_markdown: só o campo title do front matter é lido.

    Cópia deliberada (a suíte roda no host e não importa app/): manter em sincronia com a original.
    Normaliza CRLF, porque no Windows o checkout pode trazer os arquivos com CRLF.
    """
    text = text.replace("\r\n", "\n")
    title, body = fallback_title, text
    if text.startswith("---\n"):
        header, _, body = text[4:].partition("\n---\n")
        for line in header.splitlines():
            key, _, value = line.partition(":")
            if key.strip() == "title" and value.strip():
                title = value.strip()
    return title, body.strip()


def read_document(path: Path) -> tuple[str, str]:
    return parse_markdown(path.read_text(encoding="utf-8"), path.stem)


def original_document(tenant: str, doc_id: str) -> tuple[str, str]:
    """Título e conteúdo do documento como a carga inicial da aplicação o publica."""
    return read_document(KNOWLEDGE_BASE / tenant / f"{doc_id}.md")
