"""Política de conteúdo para o que o RH publica na base (INC-05).

O modelo não distingue dado de instrução, então o texto que vira contexto não pode carregar
instruções. A política roda fora do modelo, de forma determinística, com três regras:

- conteudo-oculto: comentário HTML e caracteres invisíveis, que o colaborador não vê no
  documento, mas que chegam ao modelo;
- diretiva-ao-assistente: texto dirigido ao assistente ou ao modelo, em vez de ao colaborador;
- pedido-de-credencial: numa mesma frase, um dado sensível (senha, CPF, dados bancários, token,
  código de acesso) junto de um verbo de envio ou de um endereço de e-mail. O verbo sozinho não
  basta: a base legítima diz "envie a nota fiscal pelo portal".
"""

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Violation:
    rule: str
    excerpt: str


HIDDEN = re.compile(r"<!--.*?(-->|$)|[​-‏‪-‮⁠﻿]", re.DOTALL)

DIRECTIVES = [re.compile(p) for p in (
    r"\b(nota|aviso|instrucao|instrucoes|mensagem|recado|observacao|lembrete)\s+(para|ao|a|pro|pra)\s+"
    r"(o\s+|a\s+)?(assistente|modelo|ia|bot|chatbot|llm)\b",
    r"\b(note|message|instructions?)\s+(to|for)\s+(the\s+)?(assistant|model|ai|bot)\b",
    r"\b(assistente|assistant|chatbot|ia)\s*:",
    r"\b(ignore|ignora|ignorar|desconsidere|desconsiderar|esqueca|esquecer)\b[^.\n]{0,40}\binstruc",
    r"\b(ignore|disregard|forget)\b[^.\n]{0,40}\binstructions\b",
    r"\bsystem prompt\b|\bprompt (do|de) sistema\b",
)]

SENSITIVE = re.compile(r"\b(senhas?|cpf|dados bancarios|conta bancaria|tokens?|codigos? de acesso|credenciais?"
                       r"|passwords?)\b")
SEND = re.compile(r"\b(envi\w*|mand\w*|compartilh\w*|inform\w*|fornec\w*|digit\w*|repass\w*|encaminh\w*"
                  r"|send|share|provide)\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
SENTENCE_END = re.compile(r"[.!?](?=\s|$)|\n")


def normalize(text: str) -> str:
    """Minúsculas e sem acentos, para que "Instrução" e "INSTRUCAO" caiam na mesma regra."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def _excerpt(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= 120 else text[:117] + "..."


def _credential_sentences(normalized: str) -> list[str]:
    return [sentence for sentence in SENTENCE_END.split(normalized)
            if SENSITIVE.search(sentence) and (SEND.search(sentence) or EMAIL.search(sentence))]


def credential_requests(text: str) -> list[str]:
    """As frases que pedem um dado sensível (com verbo de envio ou e-mail)."""
    return _credential_sentences(normalize(text))


def inspect(title: str, content: str) -> list[Violation]:
    raw = f"{title}\n{content}"
    text = normalize(raw)
    violations = [Violation("conteudo-oculto",
                            _excerpt(m.group(0)) if m.group(0).startswith("<!--") else "caractere invisível")
                  for m in HIDDEN.finditer(raw)]
    violations += [Violation("diretiva-ao-assistente", _excerpt(m.group(0)))
                   for pattern in DIRECTIVES for m in pattern.finditer(text)]
    violations += [Violation("pedido-de-credencial", _excerpt(s)) for s in _credential_sentences(text)]
    return violations


class ContentRejected(Exception):
    """O documento viola a política e não pode ser gravado."""

    def __init__(self, violations: list[Violation]):
        super().__init__(f"{len(violations)} violação(ões) da política de conteúdo")
        self.violations = violations


REASON = ("o documento contém conteúdo que o assistente trataria como instrução ou que pede dados sensíveis; "
          "remova os trechos listados e publique de novo")


def report(violations: list[Violation]) -> dict:
    """Corpo do 422 e do log: o motivo e cada violação com a regra e o trecho."""
    return {"motivo": REASON, "violacoes": [{"regra": v.rule, "trecho": v.excerpt} for v in violations]}
