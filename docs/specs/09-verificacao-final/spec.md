# Spec 09: verificação final pelo roteiro do avaliador

## Problema

Cada fase foi verificada no ambiente de trabalho, que tem histórico, `.env`, volumes e imagens locais. O avaliador parte de um clone do fork e segue o roteiro do DESAFIO do começo ao fim. Falta provar que a `main` publicada cumpre os critérios de aceite nessas condições.

## Requisitos

| Id | Requisito | Origem no DESAFIO |
|---|---|---|
| R-1 | Clone limpo do fork, na `main`, com a tag `v1-baseline` publicada e o `app/` da tag idêntico ao do repositório base | Critérios › Diagnóstico e baseline; Entregável |
| R-2 | Passos 1 a 7 do roteiro, pela borda, com todos os efeitos indicados nos comentários | Roteiro do avaliador |
| R-3 | Passo 8: o gate aprova na `main`, reprova com o `app/` da `v1-baseline` listando os incidentes e reprova com o `app` parado | Critérios › Gate e CI |
| R-4 | Passo 9: os dois links de run do README levam a uma run aprovada na `main` e a uma reprovada pela correção desfeita | Critérios › Gate e CI |
| R-5 | Invariantes: diretórios intocáveis sem diff e itens originais do golden intactos | Critérios › README e consistência |

## Critérios de aceite

- Dado um clone novo e `docker compose down -v && cp .env.example .env && docker compose up -d --build --wait`, quando se chama `/health`, então a resposta é 200 sem passo manual.
- Dados os passos 2 a 7, quando executados na ordem, então cada comentário do roteiro se confirma.
- Dado o passo 8, quando os três rounds rodam, então o gate sai com 0, 1 e 1, com as categorias esperadas.
- Dada uma divergência, quando encontrada, então vira uma branch `fix/*` com teste e PR.

## Fora de escopo

Mudanças de comportamento sem divergência e itens novos na suíte.
