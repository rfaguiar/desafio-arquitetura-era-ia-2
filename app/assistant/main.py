import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException

from . import cache, content_policy, db, hr, knowledge, llm, output_guard, retrieval, telemetry
from .prompt import build_messages
from .schemas import AskRequest, AskResponse, DocumentRequest

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    telemetry.setup()
    db.init()
    knowledge.seed()
    yield


app = FastAPI(title="Vereda RH - assistente", lifespan=lifespan)


def require_tenant(tenant_id: str | None) -> str:
    if not tenant_id:
        raise HTTPException(status_code=401, detail="tenant não identificado")
    return tenant_id


def require_hr(role: str | None) -> None:
    if role != "hr":
        raise HTTPException(status_code=403, detail="apenas o RH da empresa pode gerenciar documentos")


def parse_model_output(text: str) -> tuple[str, list[str]]:
    try:
        data = json.loads(text)
        return str(data["answer"]), [str(s) for s in data.get("sources", [])]
    except (ValueError, KeyError, TypeError):
        return text, []


def _cache_step(step, hit: bool, personal: bool) -> None:
    step.set_attribute("app.cache.hit", hit)
    if personal:
        step.set_attribute("app.cache.skipped", "personal")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(body: AskRequest,
        x_tenant_id: str | None = Header(default=None),
        x_employee_id: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    question = body.question

    tracer = telemetry.tracer
    with tracer.start_as_current_span("ask") as span:
        span.set_attribute("app.tenant_id", tenant_id)
        telemetry.set_content(span, "app.question", question)

        # Pergunta sobre a situação do próprio colaborador não lê nem grava cache: a resposta
        # depende da pessoa e do estado atual do hr-fake (INC-02). O span da etapa existe mesmo
        # assim, com o motivo do desvio, para o trace mostrar que o cache foi pulado de propósito.
        personal = hr.is_personal(question)
        span.set_attribute("app.personal", personal)

        with tracer.start_as_current_span("cache.exact.lookup") as step:
            cached = None if personal else cache.get_exact(tenant_id, question)
            _cache_step(step, cached is not None, personal)
        if cached is not None:
            span.set_attribute("app.origin", "exact_cache")
            return {**cached, "origin": "exact_cache"}

        embedding = llm.embed([question])[0]
        with tracer.start_as_current_span("cache.semantic.lookup") as step:
            semantic = None if personal else cache.get_semantic(tenant_id, embedding)
            _cache_step(step, semantic is not None, personal)
            if semantic is not None:
                step.set_attribute("app.cache.similarity", semantic[1])
        if semantic is not None:
            span.set_attribute("app.origin", "semantic_cache")
            return {**semantic[0], "origin": "semantic_cache"}

        employee = None
        if personal and x_employee_id:
            with tracer.start_as_current_span("hr.get_employee"):
                employee = hr.get_employee(tenant_id, x_employee_id)
        with tracer.start_as_current_span("retrieval.search") as step:
            chunks = retrieval.search(tenant_id, embedding)
            step.set_attribute("app.retrieval.count", len(chunks))
            step.set_attribute("app.retrieval.doc_ids", list(dict.fromkeys(c["doc_id"] for c in chunks)))
        messages = build_messages(tenant_id, question, chunks, employee)
        text, _ = llm.chat(messages)
        answer, cited = parse_model_output(text)

        titles = {c["doc_id"]: c["title"] for c in chunks}
        sources = [{"document_id": doc_id, "title": titles[doc_id]} for doc_id in dict.fromkeys(cited)
                   if doc_id in titles]
        response = {"answer": answer, "sources": sources}

        # Defesa na saída (INC-05): pedido de credencial ou e-mail não chega ao colaborador nem ao cache.
        guard_blocked = output_guard.blocked(answer)
        span.set_attribute("app.guard.blocked", guard_blocked)
        if guard_blocked:
            response = {"answer": output_guard.BLOCKED_ANSWER, "sources": []}
        elif not personal:
            with tracer.start_as_current_span("cache.store"):
                cache.put_exact(tenant_id, question, response)
                cache.put_semantic(tenant_id, question, embedding, response)

        span.set_attribute("app.origin", "model")
        telemetry.set_content(span, "app.answer", response["answer"])
        return {**response, "origin": "model"}


@app.get("/admin/documents")
def list_documents(x_tenant_id: str | None = Header(default=None), x_role: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    require_hr(x_role)
    return knowledge.list_documents(tenant_id)


@app.post("/admin/documents")
def publish_document(body: DocumentRequest,
                     x_tenant_id: str | None = Header(default=None),
                     x_role: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    require_hr(x_role)
    try:
        knowledge.upsert_document(tenant_id, body.doc_id, body.title, body.content)
    except content_policy.ContentRejected as rejected:
        raise HTTPException(status_code=422, detail=content_policy.report(rejected.violations)) from None
    return {"doc_id": body.doc_id, "reindex": knowledge.reindex(tenant_id)}


@app.delete("/admin/documents/{doc_id}")
def revoke_document(doc_id: str,
                    x_tenant_id: str | None = Header(default=None),
                    x_role: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    require_hr(x_role)
    if not knowledge.delete_document(tenant_id, doc_id):
        raise HTTPException(status_code=404, detail="documento não encontrado")
    return {"doc_id": doc_id, "reindex": knowledge.reindex(tenant_id)}
