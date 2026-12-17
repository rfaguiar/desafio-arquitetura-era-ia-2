# Plan 08: decisões e documentação final

## Fontes de cada documento

| Documento | Fonte |
|---|---|
| `docs/threat-model.md` | `app/assistant/` (`main.py`, `cache.py`, `knowledge.py`, `content_policy.py`, `output_guard.py`, `prompt.py`, `telemetry.py`), `otel/collector.yaml`, `edge/`, itens de `evals/*.jsonl`, ADRs 0001 a 0005 |
| README › Observabilidade | spans de `main.py` e `llm.py`, `config.capture_content`, `otel/collector.yaml`, ADR 0005 |
| README › Gate e CI | `evals/README.md` (relatório), ADR 0006 (regras e formato da saída), `docs/specs/07-gate-ci/rounds.md`, runs 50068108634 (main) e 50067151704 (PR #9) |
| README › Incidentes e Mapa de decisões | `docs/incidents/`, `docs/adr/` |
| `app/CHANGELOG.md` | commits de correção registrados em `docs/specs/status.json` |

## Passos

1. Threat model: fronteiras de confiança em tabela (o que entra, quem controla, o que a fronteira garante), ativos, tabela OWASP com exposição, mitigação, código e item da suíte, e riscos residuais.
2. Revisão dos ADRs e incidentes: conferir cada afirmação contra o código; completar a evidência do ADR 0006 com a run aprovada na `main` e ligar o ADR 0004 ao threat model.
3. README: substituir o enunciado pelas seis seções, com bash e PowerShell lado a lado onde o comando muda.
4. CHANGELOG: uma entrada por correção, no formato do arquivo (data e frase de efeito para o produto).
5. Conferência: script local que resolve os links relativos do README e do threat model e confere se cada id de item citado existe em `evals/*.jsonl`.
6. Status da fase e PR.

## Riscos

- Um id de item ou um caminho escrito errado no README passa despercebido: o passo 5 cobre.
- O README crescer e repetir os ADRs: cada seção resume e aponta para o documento de detalhe.
