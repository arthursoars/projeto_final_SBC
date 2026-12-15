"""Reconhece entidades antes de construir uma consulta. Nunca recebe Cypher da LLM."""
import re
from dataclasses import dataclass, field
from rapidfuzz.fuzz import ratio
from .config import ITEMS, ATTRS, STYLES, DAMAGE
from .guardrails import norm

ATTR_NAMES = {"FOR":r"forca|for|str", "PER":r"pericia|per|habilidade|skill",
              "MAT":r"matiz de sangue|matiz|mat|bloodtinge|tinge", "ARC":r"arcano|arc|arcane"}
STYLE_NAMES = {"rapido":r"rapid\w*|agil\w*|veloz\w*|velocidade",
               "alcance":r"alcance|area ampla|cobertura", "pesado":r"pesad\w*|impacto",
               "versatil":r"versati\w*", "elemental":r"elementa\w*",
               "distancia":r"distancia|distante\w*"}
DAMAGE_NAMES = {"fisico":r"fisic[oa]","contundente":r"contundente","perfuracao":r"perfuracao|perfurante",
                "arcano":r"arcano|arcana","sangue":r"sangue|sanguineo","raio":r"raios?|eletric[oa]|bolt",
                "fogo":r"fogo|chamas?"}

@dataclass
class Route:
    """Representa intenção, filtros e critérios extraídos de uma pergunta."""
    intencao: str
    itens: list[str] = field(default_factory=list)
    estilo: str | None = None
    dano: str | None = None
    atributos: dict = field(default_factory=dict)
    verificar: bool = False
    origem: str = ""
    pedir: str = ""

def anchors(q):
    """Localiza itens pelo nome exato ou por aproximação controlada de grafia."""
    hits = []
    words = q.split()
    for i, item in ITEMS.items():
        for alias in (item["nome"], *item["aliases"]):
            name = norm(alias)
            size = len(name.split())
            for j in range(len(words)-size+1):
                part = " ".join(words[j:j+size])
                if ratio(name, part) >= (88 if len(name)>=7 else 100):
                    hits.append((j, -size, i))
    return list(dict.fromkeys(i for _,_,i in sorted(hits)))

def extract(q):
    """Extrai atributos numéricos da pergunta e preserva o restante do texto."""
    attrs = {}
    remaining = q
    for k, names in ATTR_NAMES.items():
        pat = r"\b(?:"+names+r")\s*(?:(?:igual a|de|em|nivel)\s*)?(\d+)\b"
        rev = r"\b(\d+)\s+(?:(?:de|em)\s+)?(?:"+names+r")\b"
        m = re.search(pat,remaining) or re.search(rev,remaining)
        if m:
            attrs[k]=int(m[1])
            remaining=remaining[:m.start()]+" "+remaining[m.end():]
    return attrs, remaining

def term(q, patterns):
    """Retorna o identificador cujo padrão de palavras ocorre no texto normalizado."""
    return next((k for k,v in patterns.items() if re.search(r"\b(?:"+v+r")\b",q)),None)

def classify(text, profile=None, preference=None, previous=None, *, llm):
    """Converte pergunta, perfil e turno anterior em uma rota consultável."""
    q=norm(text)
    values, rest=extract(q)
    attrs={k:v for k,v in (profile or {}).items() if k in ATTRS and v is not None}
    observed=attrs | values
    ids=anchors(q)
    follow=bool(re.search(r"\b(por que|porque|motivo|explique|esse|essa|este|esta)\b",q))
    compare=bool(re.search(r"\b(compar\w*|diferenca\w*|versus|vs)\b",q))
    past=previous if isinstance(previous,dict) else {}
    previous=past.get("ids",[]) if past else (previous or [])
    pronoun=bool(re.search(r"\b(esse|essa|este|esta|ele|ela|isso|a recomendacao|esse item)\b",q))
    if follow and pronoun and not ids and not compare and len(previous)==1:
        ids=list(previous)
    style=term(rest, STYLE_NAMES)
    # Não confundir Matiz de Sangue, Arcano ou arma de fogo com tipo de dano.
    rest=re.sub(r"\b(matiz de sangue|armas? de fogo|atributo arcano|em arcano)\b","",rest)
    damage=term(rest,DAMAGE_NAMES)
    if ids and not re.search(r"\b(dano|tipos?|elemento)\b",q):
        damage=None
    if follow and not compare and len(ids)==1 and ids[0] in previous:
        old=past.get("rota",{})
        observed=old.get("atributos",{}) | observed
        style=style or old.get("estilo")
        damage=damage or old.get("dano")
    asks_stats=bool(re.search(r"\b(atributos?|perfil|stats|equipar|compativ\w*|meus pontos|build|(?:posso|consigo) (?:usar|utilizar|vestir|empunhar))\b",q))
    if ids and re.search(r"\b(posso|consigo)\b",q):
        asks_stats=True
    topical=bool(ids or style or damage or asks_stats or values or follow or compare or
                 re.search(r"\b(armas?|itens|equipamentos?|bloodborne|recomend\w*|estilo)\b",q))
    hint=llm.route(text,observed,previous or [])
    origin=llm.label+" + verificação em Python"
    # A LLM pode interpretar paráfrases; não pode trocar nomes reconhecidos,
    # preencher números ausentes nem indicar IDs alheios à base.
    if not ids and hint.itens and all(i in ITEMS and any(
            w in q.split() for w in norm(ITEMS[i]["nome"]).split() if len(w)>=4)
            for i in hint.itens):
        ids=list(dict.fromkeys(hint.itens))
    if not ids:
        style=style or (hint.estilo if hint.estilo in STYLES else None)
        damage=damage or (hint.dano if hint.dano in DAMAGE else None)
    for attr,v in hint.atributos.model_dump().items():
        if v is not None and str(v) in q.split() and re.search(r"\b(?:"+ATTR_NAMES[attr]+r")\b",q):
            observed.setdefault(attr,v)
    if hint.intencao!="FORA_DE_ESCOPO" and (style or damage or ids):
        topical=True
        compare=compare or hint.intencao=="COMPARAR_EQUIPAMENTOS"
        asks_stats=asks_stats or hint.intencao=="FILTRAR_POR_ATRIBUTOS"
    if not topical:
        return Route("FORA_DE_ESCOPO",origem=origin)
    if not ids and not follow and not compare and preference in STYLES:
        style=style or preference
    ask=""
    if compare or len(ids)>1:
        kind="COMPARAR_EQUIPAMENTOS"
        if len(ids)!=2:
            ask="Preciso dos nomes de dois itens cadastrados para comparar."
    elif ids or (follow and not (style or damage)):
        kind="EXPLICAR_EQUIPAMENTO"
        if not ids:
            ask="Qual equipamento? Informe o nome de um item cadastrado."
    elif (style and damage) or ((style or damage) and (observed or asks_stats)):
        kind="RECOMENDAR_COMBINADO"
    elif style:
        kind="RECOMENDAR_POR_ESTILO"
    elif damage:
        kind="FILTRAR_POR_DANO"
    elif asks_stats or values or (observed and re.search(r"\b(recomend\w*|equipamentos?|armas?)\b",q)):
        kind="FILTRAR_POR_ATRIBUTOS"
    else:
        kind="EXPLICAR_EQUIPAMENTO"
        ask="Não localizei esse item ou critério no catálogo. Escolha um dos 15 nomes ou um estilo cadastrado."
    if any(type(v) is not int or not 1<=v<=99 for v in observed.values()) or re.search(r"(?<!\w)-\s*\d|\d+[.,]\d+",text):
        ask="Use números inteiros de 1 a 99 para os atributos."
    if kind=="COMPARAR_EQUIPAMENTOS":
        style=damage=None
    return Route(kind,ids,style,damage,observed,bool(observed or asks_stats),origin,ask)
