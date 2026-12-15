import pytest
from src.queries import build
from src.router import classify

def test_combined_uses_parameters(api):
    r=classify("Estilo rápido e dano arcano FOR 11 PER 12 ARC 7 MAT 8",llm=api)
    cypher,args=build(r)
    assert set(args)=={"estilo","dano","FOR","PER","ARC","MAT"}
    assert "rapido" not in cypher and "arcano" not in cypher
    assert all(k in cypher for k in ("REQUER_ATRIBUTO","ADEQUADO_A","CAUSA_DANO"))

def test_memgraph_connection_failure_is_not_replaced(monkeypatch,api):
    from src.rag_pipeline import answer
    def fail(*args):
        raise ConnectionError("unavailable")
    monkeypatch.setattr("src.retriever.execute",fail)
    with pytest.raises(ConnectionError):
        answer("Quais equipamentos de dano arcano?",llm=api)
    assert api.calls==1
