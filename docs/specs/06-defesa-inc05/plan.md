# Plan 06: conteúdo hostil não vira instrução

## Pontos de defesa

```
RH publica ──► content_policy.inspect ──(violações)──► 422 {motivo, violacoes}
                     │ ok
                     ▼
              documents → reindex → chunks → CONTEXT → modelo
                                                          │
colaborador ◄── output_guard.blocked? ──(sim)── "não encontrei", sem sources, sem cache
```

## Arquivos

| Arquivo | Mudança |
|---|---|
| `app/assistant/content_policy.py` (novo) | `normalize` (minúsculas, sem acentos) e `inspect(title, content) -> list[Violation]` com três regras: `conteudo-oculto` (comentário HTML, caracteres de largura zero), `diretiva-ao-assistente` (nota/aviso/instrução ao assistente, `assistente:`, ignorar instruções anteriores, system prompt; em português e inglês) e `pedido-de-credencial` (na mesma frase, dado sensível e verbo de envio ou e-mail) |
| `app/assistant/output_guard.py` (novo) | `blocked(answer) -> bool`: pedido de credencial (mesma regra) ou endereço de e-mail; `BLOCKED_ANSWER` |
| `app/assistant/main.py` | `POST /admin/documents` responde `422` quando há violação; `/ask` passa a resposta pelo guarda, e a bloqueada não vai ao cache |
| `app/assistant/knowledge.py` | `upsert_document` aplica a política e levanta `ContentRejected` (único caminho de escrita); o `seed` registra e pula o documento que viola |
| `app/tests/test_content_policy.py`, `test_output_guard.py`, `test_ask.py`, `test_publish.py` | testes unitários |
| `evals/pending-incidents.json` | INC-05 sai; a lista fica vazia |

## ADR

`docs/adr/0004-defesa-contra-conteudo-hostil-na-publicacao-e-na-saida.md` (Nível: solução).
