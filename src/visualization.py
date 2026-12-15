"""Visualização da vizinhança realmente usada, com recursos incorporados."""
import math
from html import escape
from pyvis.network import Network
from .rag_pipeline import phrase

COLORS={"REQUER_ATRIBUTO":"#82b9d2","CAUSA_DANO":"#df8b80","ADEQUADO_A":"#a8c7a1"}

def graph_html(evidence, selected):
    """Gera uma visualização PyVis isolada da vizinhança de um equipamento."""
    rows=[(key,r) for key,r in evidence.items() if r["e"]["id"]==selected]
    if not rows:
        return ""
    net=Network(height="430px",width="100%",directed=True,bgcolor="#14171d",
                cdn_resources="in_line")
    net.add_node(selected,label=rows[0][1]["e"]["nome"],x=0,y=0,color="#deb577",
                 shape="box",font={"color":"#13161b","size":19},margin=12)
    for i,(key,row) in enumerate(rows):
        theta=2*math.pi*i/len(rows)
        n=row["n"]
        p=row["props"]
        caption={"REQUER_ATRIBUTO":"mín. "+str(p.get("valor_minimo","")),
                 "CAUSA_DANO":"dano","ADEQUADO_A":"estilo"}[row["rel"]]
        net.add_node(n["id"],label=n["nome"],title=escape(phrase(row)),x=int(320*math.cos(theta)),
                     y=int(175*math.sin(theta)),color=COLORS[row["rel"]],shape="box",margin=10,
                     font={"color":"#11151c","size":17})
        net.add_edge(selected,n["id"],label=f"{key} · {caption}",color="#898b92",
                     arrows="to",font={"size":14,"color":"#fbf2e2","strokeColor":"#14171d","strokeWidth":6})
    net.set_options('{"physics":{"enabled":false},"interaction":{"hover":true},"edges":{"smooth":false}}')
    html=net.generate_html(notebook=False)
    # PyVis inclui links do Bootstrap mesmo com in_line. A rede usa só vis-network.
    import re
    return re.sub(r'<link[^>]*https?://[^>]*>|<script[^>]*src="https?://[^>]*></script>',"",html,flags=re.S)
