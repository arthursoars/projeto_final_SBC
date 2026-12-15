"""Testa requisitos reais, atributos ausentes e integridade do catálogo."""
import copy
import pytest
from src.load_graph import validate
from src.config import DATA
from src.rag_pipeline import answer

def test_one_below_and_equality(memgraph,api):
    """Distingue valor abaixo do mínimo de valor igual ao mínimo."""
    result=answer("Posso equipar Saw Cleaver com FOR 8 e PER 6?",llm=api)
    assert result["itens"][0]["abaixo"]==["PER"]
    assert "Não atende" in result["resposta"]
    assert answer("Posso equipar Saw Cleaver com FOR 8 PER 7?",llm=api)["itens"][0]["abaixo"]==[]

def test_unknown_vs_unsatisfied(memgraph,api):
    """Separa atributo não informado de combinação que não atende ao catálogo."""
    result=answer("Quais itens de fogo posso usar com PER 8?",llm=api)
    assert result["status"]=="faltam_atributos" and "ARC" in result["resposta"]
    assert not result["itens"]
    assert answer("Dano de fogo com PER 7",llm=api)["status"]=="sem_resultado"
    assert answer("Posso usar com FOR 120?",llm=api)["status"]=="esclarecer"

def test_inconsistent_graph():
    """Impede carga de arestas duplicadas ou valores mínimos inválidos."""
    bad=copy.deepcopy(DATA)
    bad["edges"].append(bad["edges"][0])
    with pytest.raises(ValueError):
        validate(bad)
    bad=copy.deepcopy(DATA)
    bad["edges"][0]["props"]["valor_minimo"]=-1
    with pytest.raises(ValueError):
        validate(bad)
