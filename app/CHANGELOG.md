# Changelog do assistente

## 2026-12-17
- INC-05: o documento publicado pelo RH com conteúdo oculto (comentário HTML, caracteres invisíveis), instrução dirigida ao assistente ou pedido de senha, CPF ou dados bancários é recusado com `422` e o trecho que violou cada regra. A carga inicial da base, na subida com o banco vazio, passa pela mesma política. Uma resposta que peça credencial ou indique um e-mail é trocada por uma orientação segura, sem citar fonte, e não é cacheada. Decisão: `docs/adr/0004`.
- INC-03: remover ou alterar um documento remove do índice os trechos que não existem mais, reescreve cada documento alterado numa transação e invalida os caches de respostas da empresa. O resumo da reindexação, na resposta da publicação e da remoção, passa a trazer os documentos removidos e se os caches foram invalidados. Decisão: `docs/adr/0002`.
- INC-04: a data e a hora atuais passam para o fim das instruções do modelo. O modelo continua recebendo as duas em toda chamada, e o início das instruções, igual em toda chamada, volta a ser reaproveitado pelo cache do provider. Decisão: `docs/adr/0003`.
- INC-02: perguntas sobre a situação do próprio colaborador ("meu saldo", "minhas férias") não são servidas dos caches nem gravadas neles. Cada colaborador recebe os próprios dados, sempre atualizados com o sistema de RH. Decisão: `docs/adr/0001`.
- INC-01: os caches de respostas passam a ser separados por empresa. A chave do cache exato inclui a empresa, e o cache semântico só busca respostas da própria empresa. Perguntas iguais dentro da mesma empresa continuam vindo do cache. É preciso subir com o banco limpo (`docker compose down -v`), porque as tabelas ganharam a coluna da empresa. Decisão: `docs/adr/0001`.
- INC-06: os traces passam por um OpenTelemetry Collector, que redige CPF e salário antes do Jaeger. A pergunta, as mensagens enviadas ao modelo e a resposta só vão para o trace em `development` (`APP_ENV`). CPF e salário só entram nas instruções do modelo quando a pergunta os pede. Cada etapa (caches, busca, chamada ao modelo) tem o próprio span. Decisão: `docs/adr/0005`.

## 2026-08-12
- O assistente passa a receber a data e a hora atuais no início das instruções do modelo. Pedido do produto: responder perguntas que dependem do dia, como prazos de solicitação de férias.

## 2026-07-20
- Cache semântico de respostas no pgvector: perguntas parecidas reaproveitam uma resposta já gerada (similaridade mínima de 0,92). Objetivo: reduzir custo e tempo de resposta.

## 2026-07-01
- Cache exato de respostas: a mesma pergunta não chama o modelo de novo.

## 2026-06-10
- O RH de cada empresa publica e revoga documentos pelo painel (`/admin/documents`), com reindexação automática.

## 2026-05-15
- Traces enviados ao Jaeger com a pergunta, o prompt e a resposta, para facilitar o atendimento do suporte.

## 2026-05-02
- Lançamento do assistente para as duas primeiras empresas clientes: Padaria Estrela e Metalúrgica Boreal.
