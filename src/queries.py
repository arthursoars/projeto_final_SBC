"""Templates de leitura. Nenhum texto do usuário entra na estrutura Cypher."""
from .config import ATTRS

BASE="MATCH (e:HunterGuide:Equipamento)"
STYLE="MATCH (e)-[:ADEQUADO_A]->(:HunterGuide:EstiloCombate {id: $estilo})"
DAMAGE="MATCH (e)-[:CAUSA_DANO]->(:HunterGuide:TipoDano {id: $dano})"
# 99 é apenas um limite superior para obter candidatos parciais. O validador
# exige depois o valor real de cada atributo pertinente antes de recomendar.
REQUIREMENTS="""MATCH (e)-[q:REQUER_ATRIBUTO]->(a:HunterGuide:Atributo)
WITH e, collect(CASE a.id WHEN 'FOR' THEN $FOR >= q.valor_minimo
  WHEN 'PER' THEN $PER >= q.valor_minimo WHEN 'MAT' THEN $MAT >= q.valor_minimo
  WHEN 'ARC' THEN $ARC >= q.valor_minimo ELSE false END) AS testes
WHERE all(ok IN testes WHERE ok)"""
NEIGHBORS="""WITH DISTINCT e
MATCH (e)-[r]->(n:HunterGuide)
RETURN properties(e) AS e, type(r) AS rel, properties(r) AS props,
       properties(n) AS n ORDER BY e.nome, rel, n.id"""

def build(route):
    """Monta um template Cypher parametrizado a partir da rota interpretada."""
    parts=[BASE]
    params={}
    if route.itens:
        parts.append("WHERE e.id IN $ids")
        params["ids"]=route.itens
    if route.estilo:
        parts.append(STYLE)
        params["estilo"]=route.estilo
    if route.dano:
        parts.append(DAMAGE)
        params["dano"]=route.dano
    if route.verificar and not route.itens:
        parts.append(REQUIREMENTS)
        params.update({a:route.atributos.get(a,99) for a in ATTRS})
    return "\n".join(parts+[NEIGHBORS]),params
