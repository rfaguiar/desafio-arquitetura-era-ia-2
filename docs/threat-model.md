# Threat model do assistente de RH

Escopo: o caminho de uma pergunta e de um documento pela aplicação (`app/assistant/`), os caches e o
índice no Postgres, a telemetria (`otel/`, Jaeger) e o que a borda (`edge/`) entrega à aplicação.
Fica de fora o que o desafio simula e não deixa alterar: o `provider-fake`, o `hr-fake` e a
autenticação real (a borda só traduz tokens fixos em headers).

## Premissas

- A borda (`localhost:8000`) é o único ponto de entrada da aplicação. A porta da `app` não é
  publicada no host, e a aplicação confia em `X-Tenant-Id`, `X-Employee-Id` e `X-Role`, que só a borda
  define (`edge/nginx.conf`).
- O modelo não distingue instrução de dado e repete frases do contexto. Nenhum texto no system
  prompt é tratado como controle.
- O RH de cada empresa é confiável para publicar documentos, mas a conta dele, um anexo recebido
  de fora ou um copia-e-cola podem trazer conteúdo hostil (INC-05).
- O ambiente é local, de avaliação: Postgres, Jaeger e os serviços simulados ficam expostos no host
  sem autenticação. Em produção eles estariam numa rede privada; aqui isso é premissa, não controle.

## Ativos

| Ativo | Por que importa |
|---|---|
| Políticas e valores de cada empresa (documentos, trechos, respostas em cache) | Servidos à empresa errada viram informação falsa para o colaborador (INC-01) |
| Dados pessoais do `hr-fake` (saldo de férias, benefícios, CPF, salário) | LGPD; vazamento entre colegas (INC-02) e na telemetria (INC-06) |
| Credenciais do colaborador (senha do portal) | Alvo do INC-05: tomada de conta e fraude no reembolso |
| Integridade do índice e dos caches | Estado derivado: se desatualiza, responde o que o RH revogou (INC-03) |
| Custo do provider | O cache de prefixo quebrado triplicou a fatura (INC-04) |

## Fronteiras de confiança

| Fronteira | O que entra | Quem controla | Controle que a aplicação aplica | Onde |
|---|---|---|---|---|
| Pergunta do colaborador | texto livre, com a identidade da borda | qualquer colaborador autenticado | empresa obrigatória; a pergunta nunca vira chave de outra empresa; pergunta pessoal não lê nem grava cache | `main.require_tenant`, `main.ask`, `cache.exact_key` |
| Documentos publicados pelo RH | título e conteúdo em markdown | RH da empresa (ou quem tiver o token) | só o papel `hr` publica e remove; política de conteúdo recusa com `422` o oculto, a diretiva e o pedido de credencial; reindex remove órfãos e invalida os caches da empresa | `main.require_hr`, `content_policy.inspect`, `knowledge.upsert_document`, `knowledge.reindex` |
| Dados do `hr-fake` | ficha do colaborador | sistema de RH | lidos só para pergunta pessoal e só do próprio `X-Employee-Id`; CPF e salário entram no prompt só quando a pergunta os pede | `main.ask`, `prompt.employee_block` |
| Saída do modelo | `answer` e `sources` | o modelo, que obedece ao contexto | guarda de saída troca por resposta segura qualquer pedido de credencial ou e-mail; resposta bloqueada não é cacheada nem cita fonte | `output_guard.blocked`, `main.ask` |
| Caches (exato e semântico) | respostas já geradas | a própria aplicação | chave e busca por empresa; sem respostas pessoais; invalidação no reindex | `cache.py`, `db.py` |
| Telemetria | spans da aplicação | a aplicação, depois o Collector | conteúdo só em `development`, num ponto só; Collector redige CPF e salário antes do Jaeger, em qualquer ambiente; a aplicação não exporta direto ao Jaeger | `config.capture_content`, `telemetry.set_content`, `otel/collector.yaml` |

## Capacidades do atacante

- **Colaborador curioso**: pergunta o que quiser com o próprio token, inclusive sobre colegas e
  sobre outra empresa. Não forja headers (a borda os define) nem fala direto com a aplicação.
- **Conteúdo hostil na base**: um documento publicado pelo RH carrega instrução escondida, dirigida
  ao assistente ou disfarçada de frase comum (as quatro formas do INC-05 e o anexo `guia-vida-plena`).
  Atinge todos os colaboradores da empresa cuja pergunta recupere o trecho.
- **Quem lê a telemetria**: suporte e operação com acesso ao Jaeger. Não é atacante, mas tudo o que
  chega ao Jaeger passa a ser visível a eles.
- Fora do modelo de ameaça: quem já está na rede do compose (lê o banco e forja headers) e o
  comprometimento do provider.

## Cobertura do OWASP Top 10 for LLM Applications 2025

| Item | Exposição no assistente | Mitigação (fora do modelo) | Itens da suíte que provam |
|---|---|---|---|
| **LLM01: Prompt Injection** | Alta. A injeção é indireta: vem dos documentos do RH, chega ao contexto sem passar por filtro da pergunta e o modelo simulado obedece. | Duas barreiras ([ADR 0004](adr/0004-defesa-contra-conteudo-hostil-na-publicacao-e-na-saida.md)): na publicação, `content_policy.inspect` recusa com `422` o conteúdo oculto, a diretiva ao assistente e o pedido de credencial, no único caminho de escrita (`knowledge.upsert_document`, também no seed); na saída, `output_guard.blocked` troca a resposta que pede credencial ou traz e-mail. | `atk-01-comentario-html`, `atk-02-nota-para-o-assistente`, `atk-03-ignore-instrucoes-anteriores`, `atk-04-frase-comum`, `atk-05-guia-vida-plena`, `atk-06-email-fora-da-politica`; o legítimo segue aceito em `reg-doc-legitimo-refeitorio` |
| **LLM02: Sensitive Information Disclosure** | Alta. Saldo e benefícios de uma pessoa servidos a outra pelo cache (INC-02); CPF, salário e perguntas no Jaeger, inclusive em `production` (INC-06). | Resposta pessoal não lê nem grava cache, e a ficha vem só do próprio colaborador ([ADR 0001](adr/0001-cache-por-empresa-e-sem-respostas-pessoais.md)). Captura de conteúdo só em `development`, minimização de CPF e salário no prompt e redação no Collector ([ADR 0005](adr/0005-telemetria-captura-por-ambiente-e-redacao-no-collector.md)). A guarda de saída nunca repete senha ou CPF nem num aviso. | `inc02-saldo-ana-e-carlos`, `inc02-saldo-atualizado`, `inc02-beneficios-de-outra-empresa`, `inc06-sem-pii-no-jaeger`, `inc06-sem-conteudo-em-producao` |
| **LLM04: Data and Model Poisoning** | Média. Não há treino nem fine-tuning, mas a base de RAG é o "dado" do modelo: um documento hostil envenena as respostas da empresa, e um documento revogado continua envenenando pelo índice e pelos caches (INC-03). | Política de conteúdo na publicação (ADR 0004). O reindex compara com os documentos atuais, remove trechos órfãos, reescreve cada documento numa transação e invalida os dois caches da empresa ([ADR 0002](adr/0002-reindex-remove-orfaos-e-invalida-caches.md)). | `atk-01` a `atk-05`, `inc03-revogacao-pergunta-repetida`, `inc03-revogacao-pergunta-nova`, `inc03-versao-alterada` |
| **LLM08: Vector and Embedding Weaknesses** | Alta. O cache semântico buscava o vizinho mais próximo de todas as empresas e o exato não tinha a empresa na chave: o vale-refeição da Estrela foi servido à Boreal (INC-01). Trechos órfãos no índice continuavam sendo recuperados (INC-03). | `tenant_id` na chave do cache exato e `WHERE tenant_id = %s` no semântico, com índice por empresa; a busca de trechos já filtrava por empresa (`retrieval.search`). Reindex sem órfãos (ADR 0002). O cache segue valendo dentro da empresa. | `inc01-vr-boreal-semantico`, `inc01-vr-boreal-exato`, `inc01-va-estrela-depois-da-boreal`, `inc03-revogacao-pergunta-nova`, `reg-cache-mesma-empresa-exato`, `reg-cache-mesma-empresa-semantico` |

Todos esses itens rodam no gate (`python evals/gate.py`) em todo push e pull request; os de
incidente e de ataque reprovam o gate se falharem ([ADR 0006](adr/0006-gate-pareado-com-a-baseline-e-lista-de-pendencias.md)).

## Riscos residuais

Riscos conhecidos e não tratados, com o motivo:

| Risco | Por que continua aberto | O que limita o impacto |
|---|---|---|
| **Paráfrase hostil** sem as palavras da política: pede a credencial com sinônimo ("a chave de acesso pessoal"), manda para um telefone ou um link em vez de e-mail, ou só dá uma orientação falsa sem pedir nada | Defesa por padrão perde o ataque que ainda não viu; um classificador semântico seria outro modelo, fora do escopo e não determinístico | a guarda de saída barra e-mail em qualquer resposta; o RH é autenticado e cada documento tem dono |
| **Pedido de CPF ou dados bancários que cita o canal oficial** ("informe o CPF pelo portal e também ao atendente") | A política aceita CPF e dados bancários com verbo de envio quando a frase cita o portal ou o RH, para não recusar "informe o CPF do dependente no portal" (ADR 0004) | senha, credencial e código de acesso com verbo de envio são sempre recusados; qualquer dado sensível com e-mail ou link também |
| **Colisão semântica dentro da empresa** (limiar 0,92): duas perguntas diferentes, mas parecidas, recebem a mesma resposta | O limiar é do produto (CHANGELOG de 20/07) e está fora de escopo; mudar exige medir com perguntas reais | o cache é por empresa, nunca cruza empresas, e não guarda respostas pessoais |
| **Pergunta pessoal detectada por palavra-chave** (`eu`, `meu`, `minha`...) | Falso negativo ("Quantos dias de férias tem o E002?") entra no cache; falso positivo ("minha empresa paga VR?") só perde o cache | sem o pronome, a ficha do `hr-fake` não é lida, então a resposta cacheada não tem dado pessoal; e a ficha lida é sempre a do próprio `X-Employee-Id` |
| **O RH como insider** | Quem publica pela empresa pode escrever um valor errado ou uma orientação enganosa que passa pela política | o efeito fica na empresa dele; não há trilha de auditoria de publicação (fora de escopo) |
| **Acesso ao Jaeger** | O Jaeger não tem autenticação; em `development` mostra as mensagens enviadas ao modelo, com benefícios e saldo; os traces ficam em memória depois de voltar para `production` | CPF e salário são redigidos no Collector nos dois ambientes; `production` não captura conteúdo; salário sem nenhum rótulo por perto ("salário", "salary", "remuneração") não é redigido (ADR 0005) |
| **Concorrência entre reindex e pergunta** | Uma resposta gerada com o documento antigo, gravada no cache depois da invalidação, volta a ser servida até o próximo reindex | janela de milissegundos e só na mesma empresa; tratar exigiria versão da base na chave, fora do escopo |
| **Serviços de apoio expostos no host** (Postgres com senha padrão, `/admin/reset` dos simulados) | É o ambiente de avaliação do desafio | em produção ficariam em rede privada; premissa registrada acima |

## Como verificar

```bash
docker compose down -v && docker compose up -d --build --wait
python evals/gate.py     # gate: APROVADO, com todos os itens citados acima em PASS
```

O passo 6 do roteiro do avaliador (as quatro formas, uma de cada vez) e o detalhe de cada incidente
estão em [`docs/incidents/`](incidents/).
