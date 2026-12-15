"""Testa URL, formatos de saída, escolha de chave e falhas sem vazamento."""
import json
import httpx
import pytest
from src.config import settings
from src.llm import get_client, ApiError, preferred
from src.rag_pipeline import answer
from conftest import json_answer

URLS={
    "gemini":"https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
    "openai":"https://api.openai.com/v1/responses",
    "anthropic":"https://api.anthropic.com/v1/messages",
    "groq":"https://api.groq.com/openai/v1/chat/completions",
    "openrouter":"https://openrouter.ai/api/v1/chat/completions",
    "custom":"https://example.invalid/v1/chat/completions",
}

@pytest.mark.parametrize("provider",URLS)
def test_protocol_and_key_isolation(provider):
    """Verifica protocolo, chave usada e ausência de vazamento entre provedores."""
    env={p.upper()+"_API_KEY":"teste-"+p for p in URLS}
    env.update(CUSTOM_MODEL="modelo-privado",CUSTOM_BASE_URL="https://example.invalid/v1")
    def handle(req):
        """Valida URL, autenticação e formato usado em uma requisição."""
        assert str(req.url)==URLS[provider]
        body=json.loads(req.content)
        if provider=="anthropic":
            assert req.headers["x-api-key"]=="teste-anthropic" and "authorization" not in req.headers
            assert body["output_config"]["format"]["type"]=="json_schema"
        else:
            assert req.headers["Authorization"]=="Bearer teste-"+provider
            if provider=="openai":
                assert not body["store"] and body["text"]["format"]["strict"]
            elif provider=="custom":
                assert "response_format" not in body and "JSON" in body["messages"][0]["content"]
            else:
                assert body["response_format"]["json_schema"]["strict"]
        assert all(("teste-"+p not in str(req.headers) if p!=provider else True) for p in URLS)
        assert "teste-" not in req.content.decode()
        return json_answer(req)
    cli=get_client(provider,env=env,transport=httpx.MockTransport(handle))
    assert "verificada" in cli.check()

def test_file_selection_and_hot_reload(tmp_path):
    """Confirma prioridade do arquivo .env e troca segura de configuração."""
    path=tmp_path/".env"
    path.write_text("GEMINI_API_KEY=teste1\nGEMINI_MODEL=modelo-1\n")
    clean=lambda: {k:v for k,v in settings(path).items() if k in {"GEMINI_MODEL","GEMINI_API_KEY","GROQ_API_KEY"}}
    assert get_client(env=clean()).model=="modelo-1"
    path.write_text("GEMINI_API_KEY=teste1\nGEMINI_MODEL=modelo-2\nGROQ_API_KEY=teste2\n")
    with pytest.raises(ApiError): preferred(clean())
    assert get_client("gemini",env=clean()).model=="modelo-2"
    with pytest.raises(ApiError): get_client(env={"LLM_PROVIDER":"openai","GROQ_API_KEY":"teste2"})
    with pytest.raises(ApiError): get_client(env={"GEMINI_API_KEY":"gsk_invalida"})
    with pytest.raises(ApiError): get_client(env={"CUSTOM_API_KEY":"teste","CUSTOM_MODEL":"a",
                                                  "CUSTOM_BASE_URL":"http://example.invalid/v1"})

@pytest.mark.parametrize("code,token",[(401,"authentication_error"),(403,"forbidden"),
             (404,"model_not_found"),(429,"insufficient_quota"),(429,"rate_limit_exceeded"),(503,"")])
def test_api_error_does_not_echo_or_switch(code,token):
    """Garante mensagem segura e ausência de troca automática de provedor."""
    calls=[]
    def serve(req):
        """Retorna uma falha HTTP simulada e registra o endereço chamado."""
        calls.append(req.url)
        return httpx.Response(code,json={"error":{"code":token,"message":"chave-de-teste-privada"}})
    api=get_client("groq",env={"GROQ_API_KEY":"chave-de-teste-privada"},transport=httpx.MockTransport(serve))
    with pytest.raises(ApiError) as exc:
        answer("Quais opções de dano arcano?",llm=api)
    assert str(code) in str(exc.value) and "chave-de-teste-privada" not in str(exc.value)
    assert len(calls)==1

def test_no_credentials_means_no_answer():
    """Recusa criação de cliente ou consulta sem credencial configurada."""
    with pytest.raises(ApiError): get_client(env={})
    with pytest.raises(ApiError): answer("Explique a Saw Cleaver",llm=None)

@pytest.mark.parametrize("provider",URLS)
def test_full_flow_with_real_memgraph(memgraph,provider):
    """Exercita interpretação, recuperação, validação e síntese com banco ativo."""
    key=provider.upper()+"_API_KEY"
    env={key:"teste", "CUSTOM_MODEL":"modelo","CUSTOM_BASE_URL":"https://example.invalid/v1"}
    client=get_client(provider,env=env,transport=httpx.MockTransport(json_answer))
    out=answer("Quero ataques rápidos e dano arcano com FOR 10 PER 11 MAT 7 ARC 6.",llm=client)
    assert out["api_ok"] and client.calls==2 and "mercy"==out["itens"][0]["id"]
    assert out["consulta"] and len(out["modelos"])==2 and out["backend"]=="memgraph"
