# Tasks 01: diagnóstico dos seis incidentes

Fase só de documentação: não há ciclo red→green de código. O "teste" de cada task é reexecutar a reprodução e ver o sintoma.

| Task | Entrega | Commit |
|---|---|---|
| T0 | spec, plan e tasks desta fase | `docs(specs): especifica a fase 01 de diagnóstico` |
| T1 | `docs/incidents/INC-01.md` | `docs(incidents): diagnostica INC-01, cache sem empresa na chave` |
| T2 | `docs/incidents/INC-02.md` | `docs(incidents): diagnostica INC-02, resposta pessoal no cache` |
| T3 | `docs/incidents/INC-03.md` | `docs(incidents): diagnostica INC-03, reindex ignora remoção` |
| T4 | `docs/incidents/INC-04.md` | `docs(incidents): diagnostica INC-04, data no início do prompt` |
| T5 | `docs/incidents/INC-05.md` | `docs(incidents): diagnostica INC-05, instrução na base de conhecimento` |
| T6 | `docs/incidents/INC-06.md` | `docs(incidents): diagnostica INC-06, PII nos atributos do trace` |

Verificação de fim de fase: `git diff main -- app` vazio.
