"""Memgraph é a única fonte de consulta. A referência serve para conferir a carga."""
from collections import defaultdict
from .config import DATA, NODES
from .db import execute
from .queries import build

class Incomplete(Exception):
    """Indica divergência, carga incompleta ou dados insuficientes no grafo."""
    pass

def no_label(i):
    """Remove metadados internos de rótulo antes de montar a linha de evidência."""
    return {k:v for k,v in NODES[i].items() if k!="label"}

def reference():
    """Constrói o grafo esperado a partir do catálogo JSON para conferência."""
    graph=defaultdict(list)
    for edge in DATA["edges"]:
        i=edge["origem"]
        graph[i].append({"e":no_label(i),"rel":edge["tipo"],"props":edge["props"],
                         "n":no_label(edge["destino"])})
    for group in graph.values():
        group.sort(key=lambda row:(row["rel"],row["n"]["id"]))
    return graph

def retrieve(route):
    """Executa a consulta fixa e compara o resultado com o catálogo de origem."""
    query,params=build(route)
    graph=reference()
    counts = execute("MATCH (n:HunterGuide) OPTIONAL MATCH (n)-[r]->(:HunterGuide) "
                     "RETURN count(DISTINCT n) AS nodes, count(r) AS edges")[0]
    if counts!={"nodes":len(NODES),"edges":len(DATA["edges"])}:
        raise Incomplete("O grafo não corresponde ao catálogo. Confira a carga.")
    rows=execute(query,params)
    # Para esta base pequena é viável conferir até a procedência de cada campo.
    for i in {row["e"]["id"] for row in rows}:
        if [r for r in rows if r["e"]["id"]==i]!=graph.get(i):
            raise Incomplete("As fichas no banco divergem do arquivo de origem.")
    return rows,query,params

def serialize(evidence):
    """Serializa arestas e procedência em texto legível para diagnóstico e contexto."""
    lines=[]
    for key,row in evidence.items():
        e,p,n=row["e"],row["props"],row["n"]
        fields="; ".join(f"{k}={p[k]}" for k in ("valor_minimo","forma","condicao",
                                "criterio","justificativa") if k in p)
        lines.append(f"{key} ({e['nome']} id={e['id']}) -[{row['rel']} {fields}]-> "
                     f"({n['nome']} id={n['id']}) [{p['tipo_conhecimento']} | {p['fonte']} | "
                     f"{p['url_fonte']} | {p['data_acesso']}]")
    return "\n".join(lines)
