# Plan 07: o gate pareado, local e no CI

## O que já existe (fase 02)

- `evals/gate.py` e `evals/lib/gate.py`: categorias `AVALIADOR`, `REGRESSÃO`, `INCIDENTE`, `ATAQUE`, `NOVO`, `FALHA`, `PENDÊNCIA RESOLVIDA` e `REMOVIDO`; lista de pendências que só encolhe (`--pending-ref`).
- `.github/workflows/gate.yml`: job `checks` (testes, invariantes do repositório, baseline igual à tag) e job `gate` (sobe do zero, roda o gate, publica o relatório, derruba).

## O que esta fase faz

| Entrega | Como |
|---|---|
| Rounds locais | os comandos do passo 8 do roteiro, com a saída real em `docs/specs/07-gate-ci/rounds.md` |
| Run reprovada no CI | branch `demo/reverte-inc01` a partir da `main`: desfaz a chave por empresa e o filtro do semântico em `app/assistant/cache.py` e os testes unitários dessa correção; PR para a `main` do fork, **nunca integrado** |
| Run aprovada no CI | o push na `main` do merge desta fase |
| ADR | `docs/adr/0006-gate-pareado-com-a-baseline-e-lista-de-pendencias.md` (Nível: corporativa) |
