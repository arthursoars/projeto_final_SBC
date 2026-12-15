"""Dublês exclusivos dos testes. A aplicação exige o banco e a API."""
import json
import os
import httpx
import pytest
from src.llm import get_client

def json_answer(request,variant=None):
    """Simula os envelopes públicos, sem credencial válida nem tráfego externo."""
    body=json.loads(request.content)
    if "input" in body:
        inputs=json.loads(body["input"])
    else:
        inputs=json.loads(body["messages"][-1]["content"])
    if "subgrafo" not in inputs:
        obj={"intencao":"COMPARAR_EQUIPAMENTOS" if "Compare " in inputs["pergunta"] else "EXPLICAR_EQUIPAMENTO",
             "itens":[],"dano":None,"estilo":None,"atributos":dict.fromkeys(["MAT","PER","FOR","ARC"])}
    elif "opcoes" in inputs:
        graph=inputs["subgrafo"]
        selected=[g["filtros"][0] for g in list(graph.values())[:2]]
        if variant=="sem_filtro":
            selected=[next(k for g in graph.values() for k in g["evidencias"] if k not in inputs["opcoes"])]
        elif variant=="inexistente":
            selected=["E999"]
        elif variant=="inverso":
            selected=[list(inputs["opcoes"])[-1]]
        elif variant=="vazio":
            selected=[]
        obj={"foco":selected[0]} if len(graph)==1 else {"prioridades":selected}
    else:
        graph=inputs["subgrafo"]
        chosen=[]
        for item,group in list(graph.items())[:2]:
            links=group["filtros"] or list(group["evidencias"])[:1]
            chosen.append({"item":item,"citacoes":links,"abertura":"detalhe"})
        if variant=="item":
            chosen[0]["item"]="nao-existe"
        if variant=="citacao":
            chosen[0]["citacoes"]=["E999"]
        if variant=="outro_item":
            chosen[0]["citacoes"]=chosen[1]["citacoes"]
        obj={"sugestoes":chosen}
    raw=json.dumps(obj)
    if "input" in body:
        result={"output":[{"content":[{"type":"output_text","text":raw}]}]}
    elif "x-api-key" in request.headers:
        result={"content":[{"type":"text","text":raw}]}
    else:
        result={"choices":[{"message":{"content":raw}}]}
    return httpx.Response(200,json=result,request=request)

@pytest.fixture
def api():
    """Cria um cliente Gemini com respostas JSON simuladas por HTTPX."""
    return get_client("gemini",env={"GEMINI_API_KEY":"sem-credencial"},
                      transport=httpx.MockTransport(json_answer))

@pytest.fixture
def memgraph():
    """Exige uma integração ativa no Memgraph antes de executar o teste."""
    if os.getenv("HG_TEST_MEMGRAPH")!="1":
        pytest.skip("Ative HG_TEST_MEMGRAPH=1 com o catálogo carregado em Memgraph.")
