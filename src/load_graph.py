"""Carga transacional. Nunca apaga elementos fora do namespace HunterGuide."""
import argparse
from collections import Counter
from datetime import date
from urllib.parse import urlparse
from .config import DATA, TARGET
from .db import session

def check(condition, msg):
    """Interrompe a carga quando uma condição estrutural ou de integridade falha."""
    if not condition:
        raise ValueError(msg)

def validate(data):
    """Valida nós, arestas, procedência e relações obrigatórias antes da carga."""
    nodes = {n["id"]: n for n in data["nodes"]}
    check(len(nodes) == len(data["nodes"]), "ID repetido")
    for i, n in nodes.items():
        check(i and n["nome"] and n["label"] in {"Equipamento", *TARGET.values()}, "Nó inválido")
        if n["label"] == "Equipamento":
            check(n["categoria"] in ("arma_corpo_a_corpo", "arma_de_fogo"), i)
            check(urlparse(n["url_fonte"]).hostname == "www.bloodborne-wiki.com" and
                  n["url_fonte"].startswith("https://"), "URL inválida")
            date.fromisoformat(n["data_acesso"])
    seen, counts = set(), Counter()
    for edge in data["edges"]:
        a, typ, b, p = (edge[k] for k in ("origem", "tipo", "destino", "props"))
        check((a, typ, b) not in seen, "Aresta repetida")
        seen.add((a, typ, b))
        check(typ in TARGET and a in nodes and b in nodes and
              nodes[a]["label"] == "Equipamento" and nodes[b]["label"] == TARGET[typ],
              f"Extremos inválidos: {a}, {typ}, {b}")
        counts[a, typ] += 1
        check(p["url_fonte"] == nodes[a]["url_fonte"] and p["evidencia"] and p["fonte"]
              and p["data_acesso"] == nodes[a]["data_acesso"], f"Proveniência: {a}")
        if typ == "ADEQUADO_A":
            check(p["tipo_conhecimento"] == "curadoria" and p["criterio"] and p["justificativa"], a)
        else:
            check(p["tipo_conhecimento"] == "fato_jogo", a)
            if typ == "REQUER_ATRIBUTO":
                check(type(p["valor_minimo"]) is int and 1 <= p["valor_minimo"] <= 99, a)
            else:
                check(p["forma"] and p["condicao"], a)
    for i, n in nodes.items():
        if n["label"] == "Equipamento":
            check(all(counts[i, typ] for typ in TARGET), f"Ficha incompleta: {i}")
    return len(nodes), len(seen)

def load(reset=False):
    """Cria ou atualiza o grafo HunterGuide em uma única transação Bolt."""
    totals = validate(DATA)
    with session() as s, s.begin_transaction() as tx:
        if reset:
            tx.run("MATCH (n:HunterGuide) DETACH DELETE n").consume()
        # Os únicos identificadores interpolados pertencem a listas fechadas.
        for label in ["Equipamento", *TARGET.values()]:
            rows = [{k:v for k,v in n.items() if k != "label"} for n in DATA["nodes"] if n["label"] == label]
            tx.run(f"UNWIND $rows AS row MERGE (n:HunterGuide:{label} {{id: row.id}}) SET n = row",
                   rows=rows).consume()
        for typ, target in TARGET.items():
            rows = [r for r in DATA["edges"] if r["tipo"] == typ]
            tx.run(f"""UNWIND $rows AS row
                MATCH (a:HunterGuide:Equipamento {{id: row.origem}}),
                      (b:HunterGuide:{target} {{id: row.destino}})
                MERGE (a)-[r:{typ}]->(b) SET r = row.props""", rows=rows).consume()
        nn = tx.run("MATCH (n:HunterGuide) RETURN count(n) AS n").single()["n"]
        nr = tx.run("MATCH (:HunterGuide)-[r]->(:HunterGuide) RETURN count(r) AS n").single()["n"]
        check((nn, nr) == totals, "Versão diferente no banco. Confira os dados e use --reset.")
        tx.commit()
    return {"nos": nn, "arestas": nr}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reset", action="store_true", help="Remove e recria apenas os nós :HunterGuide e suas ligações.")
    ap.add_argument("--check", action="store_true", help="Só valida o JSON, sem acessar o banco.")
    args = ap.parse_args()
    print(validate(DATA) if args.check else load(args.reset))
