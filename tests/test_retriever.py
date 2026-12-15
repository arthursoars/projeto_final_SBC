"""Testa casos de referência, continuidade e integridade do grafo."""
from src.rag_pipeline import answer
from scripts.run_evaluation import evaluate
from src.visualization import graph_html

def test_reference_cases(memgraph,api):
    """Confirma todos os casos estruturais do roteiro de avaliação."""
    report=evaluate(api)
    assert report["aprovados"]==10,[c["id"] for c in report["casos"] if not c["aprovado"]]

def test_alias_typo_and_previous(memgraph,api):
    """Aceita grafia próxima e recupera contexto do turno anterior único."""
    for label in ("Saw Clever","cutelo serrado"):
        result=answer("Explique "+label,llm=api)
        assert result["itens"][0]["id"]=="cleaver"
    out=answer("Por que esse?",previous=["cleaver"],llm=api)
    assert "Saw Cleaver" in out["resposta"] and "Curadoria" in out["resposta"]
    assert answer("Por que esse?",previous=["axe","cane"],llm=api)["status"]=="esclarecer"

def test_graph_has_inline_library(memgraph,api):
    """Verifica conteúdo e recursos incorporados da visualização do grafo."""
    res=answer("Dano de fogo",llm=api)
    html=graph_html(res["evidencias"],"flame")
    assert "Flamesprayer" in html and "vis.Network" in html
    assert '<script src="https:' not in html

def test_preserve_reason_of_recommendation(memgraph,api):
    """Preserva filtros anteriores ao explicar o mesmo item em outro turno."""
    first=answer("Estilo rápido e dano arcano com FOR 10 PER 11",llm=api)
    prev={"ids":[i["id"] for i in first["itens"]],"rota":first["rota"]}
    second=answer("Por que esse?",llm=api,previous=prev)
    assert "Ataques rápidos" in second["resposta"] and "PER 11 ≥ 11" in second["resposta"]
    assert answer("Explique um item desconhecido",llm=api,previous=prev)["status"]=="esclarecer"
