"""Orquestra a pipeline completa: entrada, intenção, consulta, validação e síntese."""
from dataclasses import asdict
from .config import NODES
from .guardrails import block,verify_plan
from .llm import ApiError, Choice, Plan
from .router import classify
from .retriever import retrieve,serialize,Incomplete
from .validator import validate,requirement_text

def phrase(row):
    """Converte uma aresta recuperada em uma frase neutra e verificável."""
    n,p=row["n"],row["props"]
    if row["rel"]=="REQUER_ATRIBUTO":
        return f"Fato do jogo: exige {p['valor_minimo']} em {n['nome']}."
    if row["rel"]=="CAUSA_DANO":
        return f"Fato do jogo: dano de tipo {n['nome']} (forma: {p['forma']}). {p['condicao']}"
    return f"Curadoria: {n['nome']}. {p['justificativa']}"

def render(items,evidence,route,choices):
    """Formata a resposta textual, os destaques e as citações verificadas."""
    by_id={item["id"]:item for item in items}
    if route.intencao=="COMPARAR_EQUIPAMENTOS":
        a,b=items
        shared=set(a["danos"]) & set(b["danos"])
        both=", ".join(NODES[i]["nome"] for i in sorted(shared))
        intro=f"**Comparação:** {a['nome']} vs. {b['nome']}. "
        intro+="Tipos de dano em comum: "+both+"." if shared else "Não há tipos de dano em comum nas duas fichas."
    elif route.itens and (route.verificar or route.estilo or route.dano):
        item=items[0]
        pick=choices[0]
        refs={row["n"]["id"]:code for code,row in evidence.items()
              if row["rel"]=="REQUER_ATRIBUTO" and row["e"]["id"]==item["id"]}
        req=requirement_text(item,route.atributos,refs)
        verdict="Não atende ao mínimo." if item["abaixo"] else "Mínimos atendidos."
        lines=[f"**Explicação detalhada — {item['nome']}**"]
        if route.verificar:
            lines.append(f"1. **Checagem de atributos:** {req} — **{verdict}**")
        step=2 if route.verificar else 1
        for key in dict.fromkeys(pick.citacoes):
            row=evidence[key]
            n,p=row["n"],row["props"]
            if row["rel"]=="REQUER_ATRIBUTO" and key in refs.values():
                continue
            if row["rel"]=="ADEQUADO_A":
                lines.append(
                    f"{step}. **Regra de estilo (Curadoria — {n['nome']}):** "
                    f"critério aplicado pela equipe: *{p['criterio']}* "
                    f"Aplicação nesta arma: {p['justificativa']} `[{key}]`"
                )
            elif row["rel"]=="CAUSA_DANO":
                lines.append(
                    f"{step}. **Regra de dano (Fato do jogo — {n['nome']}):** "
                    f"presente na forma `{p['forma']}`. {p['condicao']} `[{key}]`"
                )
            else:
                lines.append(f"{step}. {phrase(row)} `[{key}]`")
            step+=1
        extras_dano=[NODES[d]["nome"] for d in item["danos"] if d!=route.dano]
        extras_estilo=[NODES[s]["nome"] for s in item["estilos"] if s!=route.estilo]
        extras=[]
        if extras_dano:
            extras.append("outros danos: "+", ".join(extras_dano))
        if extras_estilo:
            extras.append("outros estilos: "+", ".join(extras_estilo))
        if extras:
            lines.append(f"**Além dos filtros pedidos, a ficha também possui:** {'; '.join(extras)}.")
        return "\n\n".join(lines)
    elif route.itens:
        intro=f"**Ficha de {items[0]['nome']}:**"
    else:
        filters=" e ".join(NODES[x]["nome"] for x in (route.estilo,route.dano) if x)
        intro=("Encontrei **1 item**" if len(items)==1 else f"Encontrei **{len(items)} itens**")
        intro+=(" para **"+filters+"**" if filters else "")+(" com os mínimos atendidos." if route.verificar else ".")
        if not route.verificar:
            intro+=" *(Atributos do personagem não verificados.)*"
    segments=[intro]
    prefixes={"destaque":"Destaque","alternativa":"Outra opção","detalhe":"Detalhes"}
    for pick in choices:
        item=by_id[pick.item]
        refs={row["n"]["id"]:code for code,row in evidence.items()
              if row["rel"]=="REQUER_ATRIBUTO" and row["e"]["id"]==pick.item}
        req=requirement_text(item,route.atributos,refs)
        verdict=""
        if route.verificar:
            verdict=" — **Não atende ao mínimo.**" if item["abaixo"] else " — **Mínimos atendidos.**"
        header=f"**{item['nome']}**" if route.itens else f"**{prefixes[pick.abertura]} — {item['nome']}**"
        lines=[f"{header}{verdict}", f"- **Requisitos:** {req}"]
        for key in dict.fromkeys(pick.citacoes):
            if evidence[key]["rel"]=="REQUER_ATRIBUTO" and key in refs.values():
                continue
            texto=phrase(evidence[key])
            rotulo,corpo=texto.split(": ",1)
            lines.append(f"- **{rotulo}:** {corpo} `[{key}]`")
        segments.append("\n".join(lines))
    rest=[it["nome"] for it in items if it["id"] not in {c.item for c in choices}]
    if rest:
        segments.append("**Também atendem aos filtros:** "+", ".join(rest)+".")
    return "\n\n".join(segments)

def pack(evidence,route):
    """Representação compacta do subgrafo para reduzir consumo por requisição."""
    groups={}
    for key,row in evidence.items():
        e,n,p=row["e"],row["n"],row["props"]
        g=groups.setdefault(e["id"],{"nome":e["nome"],"filtros":[],"evidencias":{}})
        if n["id"] in (route.dano, route.estilo):
            g["filtros"].append(key)
        if row["rel"]=="REQUER_ATRIBUTO":
            detail=p["valor_minimo"]
        elif row["rel"]=="CAUSA_DANO":
            detail=p["forma"]
        else:
            detail=p["justificativa"]
        g["evidencias"][key]=[row["rel"],n["nome"],detail]
    return groups

def filter_options(compact):
    """Vincula cada ênfase ao item e a todos os filtros que satisfaz."""
    options={}
    for item,group in compact.items():
        required=group["filtros"]
        for focus in required:
            ordered=[focus]+[k for k in required if k!=focus]
            options[focus]={"item":item,"citacoes":ordered}
    return options

def from_priorities(priorities,options):
    """A ordem vem da API. Nunca escolha por conta própria se a resposta for inválida."""
    if not priorities:
        raise ValueError("O modelo não selecionou uma evidência para destacar.")
    picks={}
    for key in priorities:
        if key not in options:
            raise ValueError("O modelo escolheu um código fora das opções desta consulta.")
        option=options[key]
        item=option["item"]
        if item not in picks:
            picks[item]=Choice(**option,abertura="alternativa" if picks else "destaque")
    return Plan(sugestoes=list(picks.values()))

DEBUG_LOGS = True

def _log(etapa, detalhe):
    """Registra uma etapa da consulta com detalhes úteis para diagnóstico."""
    if DEBUG_LOGS:
        print(f"[{etapa}] {detalhe}", flush=True)


def answer(text, profile=None, preference=None, previous=None, *, llm):
    """Executa a consulta GraphRAG e devolve estado, evidências e resposta final."""
    out={"pergunta":text,"backend":"memgraph","intencao":"FORA_DE_ESCOPO","status":"fora_de_escopo",
         "itens":[],"evidencias":{},"consulta":"","parametros":{},"contexto":"",
         "rota":{},"geracao":"sem síntese","resposta":"","api_ok":False,"modelos":{}}
    def stop(status,msg):
        """Atualiza o estado de parada e mantém o formato de saída uniforme."""
        _log("PARADA", f"status={status} | msg={msg}")
        out.update(status=status,resposta=msg)
        return out

    _log("1/6 ENTRADA", f"pergunta={text!r} | perfil={profile} | pref={preference} | turno_anterior={previous}")
    msg=block(text)
    if msg:
        _log("GUARDRAIL ENTRADA", f"bloqueado: {msg}")
        return stop("fora_de_escopo",msg)
    if llm is None:
        raise ApiError("Preencha uma chave no .env para iniciar uma consulta.")

    route=classify(text,profile,preference,previous,llm=llm)
    _log("2/6 ROTEAMENTO", f"origem={route.origem} | intencao={route.intencao} | itens={route.itens} | "
         f"estilo={route.estilo} | dano={route.dano} | attrs={route.atributos} | verificar={route.verificar}")
    out["modelos"]["interpretacao"]=llm.label
    out.update(rota=asdict(route),intencao=route.intencao,geracao="Interpretação: "+llm.label)
    if route.intencao=="FORA_DE_ESCOPO":
        return stop("fora_de_escopo","Consulte equipamentos, atributos, tipos de dano e estilos de Bloodborne.")
    if route.pedir:
        return stop("esclarecer",route.pedir)

    try:
        rows,query,params=retrieve(route)
    except Incomplete as error:
        return stop("base_incompleta",str(error))
    _log("3/6 MEMGRAPH", f"{len(rows)} arestas retornadas | params={params}")
    out.update(consulta=query,parametros=params)

    status,items,msg=validate(rows,route)
    _log("4/6 VALIDAÇÃO", f"status={status} | aprovados={[i['id'] for i in items]}")
    if status!="ok":
        return stop(status,msg)

    allowed=[i["id"] for i in items]
    evidence={f"E{k}":r for k,r in enumerate((r for r in rows if r["e"]["id"] in allowed),1)}
    compact=pack(evidence,route)
    options=filter_options(compact)
    if route.estilo or route.dano:
        expected={v for v in (route.estilo,route.dano) if v}
        for group in compact.values():
            if {evidence[k]["n"]["id"] for k in group["filtros"]}!=expected:
                return stop("base_incompleta","O grafo não comprovou todos os filtros da pergunta.")
    try:
        if options:
            _log("5/6 SÍNTESE", f"modo=prioritize | opcoes={list(options.keys())}")
            priorities=llm.prioritize(text,asdict(route),compact,options)
            plan=from_priorities(priorities,options)
            out.update(opcoes=options,prioridades=priorities)
        else:
            _log("5/6 SÍNTESE", f"modo=synthesize | itens_permitidos={allowed}")
            plan=llm.synthesize(text,asdict(route),compact)
        choices=verify_plan(plan,evidence,allowed)
        if route.itens and set(allowed)!={p.item for p in choices}:
            raise ValueError("O modelo omitiu uma das fichas solicitadas.")
        for p in choices:
            if not set(compact[p.item]["filtros"]).issubset(p.citacoes):
                raise ValueError("Faltou comprovar um filtro de estilo ou dano.")
    except ValueError as err:
        _log("GUARDRAIL SAÍDA", f"rejeitado: {err}")
        raise ApiError(f"Resposta rejeitada. {err}") from None

    _log("6/6 FINALIZADO", f"plano={[c.model_dump() for c in choices]} | evidencias={len(evidence)}")
    out["modelos"]["sintese"]=llm.label
    out.update(status="ok",itens=items,evidencias=evidence,contexto=serialize(evidence),
               api_ok=True,geracao="API · "+llm.label,contexto_api=compact,
               plano=[c.model_dump() for c in choices],resposta=render(items,evidence,route,choices))
    return out
