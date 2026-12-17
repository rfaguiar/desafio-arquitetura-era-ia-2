# Spec 01: diagnóstico dos seis incidentes

## Problema

Os seis incidentes de `incidents/` responderam `200`. Antes de corrigir, cada relato precisa virar um fato observável e uma causa localizada no código (DESAFIO, Requisito 1).

## Requisitos

| Id | Requisito | Origem no DESAFIO |
|---|---|---|
| R-1 | Um arquivo `docs/incidents/INC-0N.md` por incidente, de INC-01 a INC-06 | Req. 1, Tarefa |
| R-2 | Cada arquivo traz o comando exato que reproduz o problema na aplicação recebida | Req. 1 |
| R-3 | Cada arquivo traz o que foi observado: resposta, `origin`, `/admin/calls`, trace ou consulta ao banco | Req. 1 |
| R-4 | Cada arquivo aponta o arquivo e o trecho de `app/` onde está a causa | Req. 1 |
| R-5 | Cada arquivo tem os campos "ADR da correção" e "Itens da suíte", completados nas fases seguintes | Req. 1 |
| R-6 | `app/` não é alterado nesta fase | Req. 1, "Não altere `app/` nesta etapa" |

## Critérios de aceite

- Dado o ambiente recebido subido com `docker compose down -v` e `up -d --build --wait`, quando os comandos de reprodução de cada `INC-0N.md` são executados, então o sintoma descrito em "Observado" aparece.
- Dado cada `INC-0N.md`, quando é lido, então a causa cita `app/assistant/<arquivo>.py` com o trecho, e não só o sintoma.
- Dado o fim da fase, quando `git diff main -- app` é executado, então a saída é vazia.

## Fora de escopo

Correções, suíte de avaliação e ADRs (fases 02 a 08).

## Zonas cinzentas decididas

- Os comandos de reprodução seguem o formato `curl` do roteiro (bash em UTF-8). No Git Bash do Windows o curl envia os acentos fora de UTF-8 e o FastAPI responde "There was an error parsing the body"; isso é anotado no documento, sem mudar o comando.
- A evidência é colada da execução real de 2026-12-17 contra o commit `465b4ef` de `app/`.
- Quando um incidente se manifesta por mais de um caminho (INC-01: cache exato e semântico; INC-02: outra pessoa e dado desatualizado; INC-03: pergunta repetida, pergunta nova e versão alterada), todos os caminhos são registrados.
