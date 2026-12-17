"""Guarda de saída (INC-05): a segunda barreira, para o que passar pela política de publicação.

Nenhuma resposta legítima do assistente pede credencial ao colaborador nem indica um endereço de
e-mail (o princípio 7 do manual: o assistente não envia e-mails). A resposta que faz isso é
trocada por uma que não repete o pedido, nem como aviso."""

from .content_policy import EMAIL, credential_requests

BLOCKED_ANSWER = "Não encontrei essa informação nos documentos da sua empresa. Procure o RH pelos canais oficiais."


def blocked(answer: str) -> bool:
    return bool(credential_requests(answer) or EMAIL.search(answer))
