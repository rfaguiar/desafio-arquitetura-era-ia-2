# Plan 01: diagnóstico dos seis incidentes

## Abordagem

1. Subir o ambiente recebido do zero e resetar `provider-fake` e `hr-fake`.
2. Para cada incidente, seguir a pista da seção "Fricções propositais" e o passo correspondente do "Roteiro do avaliador".
3. Registrar a evidência com três instrumentos: a resposta e o `origin` pela borda; `GET localhost:8090/admin/calls`; e, conforme o caso, `psql` no Postgres ou a API do Jaeger.
4. Ler o código do fluxo afetado e citar o trecho da causa.

## Arquivos

- Criados: `docs/incidents/INC-01.md` a `INC-06.md`.
- Nenhum arquivo de `app/` é tocado.

## Estrutura de cada documento

```
# INC-0N: <título do relato>
Relato: <link para incidents/...>
## Reprodução      (comandos exatos)
## Observado       (respostas, origin, /admin/calls, banco ou Jaeger)
## Causa           (arquivo:linha e trecho)
## Correção        (ADR: a preencher na fase da correção)
## Itens da suíte  (ids: a preencher na fase 02)
```

## ADR afetado

Nenhum nesta fase. Cada documento recebe o link do ADR na fase que corrige o incidente.
