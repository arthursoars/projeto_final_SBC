"""Confirma todos os mínimos e explica lacunas. Entrada ausente não equivale a zero."""
from .config import ATTRS, NODES

def validate(rows,route):
    """Agrupa evidências, exige mínimos aplicáveis e separa estados de resposta."""
    if not rows:
        return "sem_resultado",[], "Nenhum item deste catálogo atende à combinação pedida."
    items={}
    missing=set()
    for row in rows:
        e,p,n=row["e"],row["props"],row["n"]
        item=items.setdefault(e["id"],dict(id=e["id"],nome=e["nome"],url=e["url_fonte"],
                               requisitos={},danos=[],estilos={},faltam=[],abaixo=[]))
        if row["rel"]=="REQUER_ATRIBUTO":
            item["requisitos"][n["id"]]=p["valor_minimo"]
        elif row["rel"]=="CAUSA_DANO":
            item["danos"].append(n["id"])
        elif row["rel"]=="ADEQUADO_A":
            item["estilos"][n["id"]]=p["justificativa"]
    if route.itens and set(route.itens)!=set(items):
        return "sem_resultado",[],"Não encontrei as fichas com todos os critérios solicitados."
    passed=[]
    for item in items.values():
        if not all(item[k] for k in ("requisitos","danos","estilos")):
            return "base_incompleta",[],"Dados insuficientes para verificar as fichas."
        if route.dano and route.dano not in item["danos"]:
            continue
        if route.estilo and route.estilo not in item["estilos"]:
            continue
        if route.verificar:
            for a,minimum in item["requisitos"].items():
                value=route.atributos.get(a)
                if value is None:
                    item["faltam"].append(a)
                elif value<minimum:
                    item["abaixo"].append(a)
            if item["abaixo"] and not route.itens:
                continue
            if not item["abaixo"]:
                missing.update(item["faltam"])
        passed.append(item)
    if not passed:
        return "sem_resultado",[],"Nenhum item deste catálogo atende à combinação pedida."
    if missing:
        names=", ".join(f"{NODES[a]['nome']} ({a})" for a in ATTRS if a in missing)
        return "faltam_atributos",[],f"Para verificar todos os itens possíveis, informe: {names}. Não presumi valores."
    if route.itens:
        passed.sort(key=lambda i:route.itens.index(i["id"]))
    return "ok",passed,""

def requirement_text(item,profile,refs=None):
    """Descreve requisitos mínimos e compara cada valor conhecido do perfil."""
    parts=[]
    for k in ATTRS:
        if k in item["requisitos"]:
            v=item["requisitos"][k]
            if k in profile:
                op="≥" if profile[k]>=v else "<"
                parts.append(f"{k} {profile[k]} {op} {v}")
            else:
                parts.append(f"{k} ≥ {v}")
            if refs and k in refs:
                parts[-1]+=f" [{refs[k]}]"
    return " · ".join(parts)
