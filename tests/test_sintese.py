"""Regressões da apresentação: só a API define a ênfase, sempre entre provas do grafo."""
import json
import httpx
import pytest
from conftest import json_answer
from src.llm import get_client, ApiError
from src.rag_pipeline import answer

PERGUNTA="Quero ataques rápidos e dano arcano com FOR 10 PER 11 MAT 7 ARC 6."

def gemini(send,format="auto"):
    """Cria cliente Gemini simulado com formato de saída selecionável."""
    return get_client("gemini",env={"GEMINI_API_KEY":"simulada","LLM_FORMAT":format},
                      transport=httpx.MockTransport(send))

@pytest.mark.parametrize("format",["auto","prompt"])
def test_single_focus_covers_all_proofs(memgraph,format):
    """Exige que uma única opção priorizada cubra estilo e dano pedidos."""
    def reply(req):
        """Confere esquema e opções enviadas antes de simular a prioridade."""
        data=json.loads(req.content)
        message=json.loads(data["messages"][-1]["content"])
        if "opcoes" in message:
            assert set(message["opcoes"])=={"E2","E3"}
            assert message["opcoes"]["E3"]=={"item":"mercy","citacoes":["E3","E2"]}
            if format=="auto":
                fields=data["response_format"]["json_schema"]["schema"]["properties"]
                assert fields["foco"]["enum"]==["E2","E3"]
            else:
                assert "response_format" not in data
        return json_answer(req,variant="inverso")
    client=gemini(reply,format)
    res=answer(PERGUNTA,llm=client)
    assert res["prioridades"]==["E3"] and res["api_ok"] and client.calls==2
    assert res["plano"][0]["citacoes"]==["E3","E2"]
    assert res["resposta"].index("[E3]")<res["resposta"].index("[E2]")
    assert "FOR 10 ≥ 7 [E6]" in res["resposta"] and "PER 11 ≥ 11 [E7]" in res["resposta"]

def test_minimum_cannot_be_overridden(memgraph,api):
    """Impede recomendação quando um atributo real fica abaixo do mínimo."""
    res=answer(PERGUNTA.replace("PER 11","PER 10"),llm=api)
    assert api.calls==1 and res["status"]=="sem_resultado" and not res["itens"]

@pytest.mark.parametrize("q,variant",[(PERGUNTA,"inexistente"),("Quais itens de ataques rápidos?","vazio")])
def test_invalid_or_empty_focus_never_yields_recommendation(memgraph,q,variant):
    """Recusa prioridade inexistente, vazia ou fora do subgrafo."""
    with pytest.raises(ApiError,match="rejeitada"):
        answer(q,llm=gemini(lambda req:json_answer(req,variant)))

def test_synthesis_api_error_is_not_silenced(memgraph):
    """Propaga falha da etapa de síntese em vez de produzir resultado vazio."""
    def reply(req):
        """Falha na síntese após permitir a interpretação da pergunta."""
        message=json.loads(json.loads(req.content)["messages"][-1]["content"])
        if "opcoes" in message:
            return httpx.Response(429,json={"error":{"code":"rate_limit_exceeded"}})
        return json_answer(req)
    with pytest.raises(ApiError,match="429"):
        answer(PERGUNTA,llm=gemini(reply))

def test_greeting_does_not_request_stats(api):
    """Mantém saudação fora do domínio sem solicitar atributos ao usuário."""
    out=answer("Posso perguntar?",llm=api)
    assert not out["consulta"] and out["status"]=="fora_de_escopo"
