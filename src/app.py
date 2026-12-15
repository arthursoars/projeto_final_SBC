"""Define a interface Streamlit do HunterGuide e coordena consulta e histórico."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import streamlit as st
import streamlit.components.v1 as components
from src.config import ATTRS, NODES, ITEMS, STYLES
from src.llm import available, preferred, get_client, LABELS, ApiError
from neo4j.exceptions import DriverError, Neo4jError
from src.rag_pipeline import answer,phrase
from src.validator import requirement_text
from src.visualization import graph_html

st.set_page_config(page_title="HunterGuide • Bloodborne",page_icon="◇",layout="wide")
st.markdown("""<style>
[data-testid="stMainBlockContainer"]{max-width:1170px;padding-top:3.5rem;padding-bottom:3rem}
h1,h2,h3{letter-spacing:-.025em}
[data-testid="stSidebar"]{border-right:1px solid #373436}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.65rem}
[data-testid="stSidebar"] h2{font-size:1.72rem}
.kicker{font:600 11px/1.4 monospace;color:#d6ad7d;text-transform:uppercase;letter-spacing:.21em}
.mast{border-top:1px solid #5d4a38;border-bottom:1px solid #514338;
background:radial-gradient(ellipse at 94% 100%,#41262c 0%,transparent 58%),#181b23;
padding:25px 30px 27px;margin-bottom:8px;position:relative;overflow:hidden}
.mast h1{font:400 clamp(40px,5.2vw,68px)/1.1 Georgia,serif!important;padding:7px 0 4px;color:#f6eada}
.mast p{color:#c2bec1;margin:0;max-width:77%;font-size:1rem}
.mark{position:absolute;right:5%;top:50%;transform:translateY(-50%);width:14%;max-height:155px}
[data-testid="stButton"] button{border:1px solid #4c4440;background:#21232a;font-weight:500}
[data-testid="stButton"] button:hover{border-color:#d3ab77;color:#e7bd88}
[data-testid="stChatMessage"]{background:#191d25;border:1px solid #333742}
[data-testid="stExpander"] details{border-color:#41424b}
a{color:#dfb67e!important}
</style>""",unsafe_allow_html=True)
state=st.session_state
if "history" not in state:
    state.history=[]
    state.previous=[]
    state.turn=0

def clear():
    """Limpa conversa, perfil e preferências mantidos na sessão do navegador."""
    state.history=[]
    state.previous=[]
    for k in (*ATTRS,"style"):
        state.pop(k,None)

with st.sidebar:
    st.markdown('<div class="kicker">01 &nbsp; / &nbsp; Preferências</div>',unsafe_allow_html=True)
    st.header("Seu personagem")
    st.caption("Preencha o perfil uma vez. Números escritos na pergunta têm prioridade.")
    cols=st.columns(2)
    for j,k in enumerate(ATTRS):
        with cols[j%2]:
            st.number_input(f"{NODES[k]['nome']} · {k}",min_value=1,max_value=99,value=None,step=1,
                            placeholder="—",key=k)
    profile={k:state[k] for k in ATTRS if state[k] is not None}
    pref=st.selectbox("Estilo preferido",[None,*STYLES],format_func=lambda x:STYLES[x]["nome"] if x else "Qualquer estilo",key="style")
    st.button("Limpar conversa e perfil",on_click=clear,use_container_width=True)
    st.divider()
    st.markdown('<div class="kicker">02 &nbsp; / &nbsp; Conexão</div>',unsafe_allow_html=True)
    st.markdown("**Memgraph · Cypher**")
    st.caption("Os resultados vêm do grafo do HunterGuide.")
    keys=available()
    llm=None
    if not keys:
        st.info("Preencha uma chave no arquivo .env e clique em Recarregar configuração.")
        st.markdown("[Criar chave Gemini](https://aistudio.google.com/apikey) · [Criar chave Groq](https://console.groq.com/keys)")
    else:
        try:
            selected=preferred()
        except ApiError:
            selected=None
        if len(keys)>1 or selected not in keys:
            selected=st.selectbox("Provedor da API",keys,format_func=lambda p:LABELS[p],
                                   index=keys.index(selected) if selected in keys else None,
                                   placeholder="Escolha um provedor")
        if selected:
            try:
                llm=get_client(selected)
            except ApiError as err:
                st.error(str(err))
            else:
                st.markdown("**"+LABELS[selected]+"**")
                st.text(llm.model)
                st.caption("Chave configurada. Perguntas e evidências seguem para a API escolhida.")
                if st.button("Testar API",use_container_width=True,help="Faz uma chamada curta ao modelo. Pode consumir cota."):
                    with st.spinner("Conferindo acesso…"):
                        try:
                            st.success(llm.check())
                        except ApiError as err:
                            st.error(str(err))
    st.button("Recarregar configuração",use_container_width=True,help="Lê novamente as chaves e modelos do .env.")
    with st.expander("Itens cadastrados"):
        for e in sorted(ITEMS.values(),key=lambda x:x["nome"]):
            st.markdown(f"[{e['nome']}]({e['url_fonte']})")
    st.caption("UFPB · Sistemas Baseados em Conhecimento  \nGabriel Rafá Martins Freire  \nJosé Artur Soares Afreu")

st.markdown("""<div class="mast"><div class="kicker">Bloodborne &nbsp; / &nbsp; Jogo base</div>
<h1>HunterGuide</h1><p>Encontre equipamentos pelo perfil do personagem e veja as relações que justificam cada escolha.</p>
<svg class="mark" viewBox="0 0 140 160" fill="none" stroke="#ccaa78" stroke-width="1.2" aria-hidden="true">
<circle cx="70" cy="80" r="61" opacity=".6"/><circle cx="70" cy="80" r="53" opacity=".38"/>
<path d="M70 4L113 80 70 156 27 80Z M4 80H136 M70 4V156 M36 41L104 119 M36 119L104 41" opacity=".6"/>
<path d="M70 35L95 80 70 125 45 80Z" fill="#302328"/><path d="M70 56L81 80 70 104 59 80Z" fill="#d9b880"/>
<circle cx="70" cy="80" r="5" fill="#352529"/></svg></div>""",unsafe_allow_html=True)
examples=[("Estilo rápido","Quais armas combinam com ataques rápidos?"),
          ("Perfil de exemplo","O que posso usar com FOR 12, PER 10, MAT 8, ARC 6?"),
          ("Cruzar filtros","Quero ataques rápidos e dano arcano com FOR 10 PER 11 MAT 7 ARC 6."),
          ("Comparar dois itens","Compare Saw Cleaver e Threaded Cane.")]
picked=None
cols=st.columns(4)
for col,(label,question) in zip(cols,examples):
    if col.button(label,help=question,use_container_width=True,disabled=llm is None):
        picked=question

def show_result(res,turn,latest):
    """Exibe resposta, tabelas, evidências, grafo e contexto da consulta."""
    with st.chat_message("user"):
        st.text(res["pergunta"])
    with st.chat_message("assistant"):
        source="Memgraph · Cypher  /  " if res["consulta"] else ""
        st.caption(source+res["geracao"])
        st.markdown(res["resposta"])
        if not latest:
            return
        evidence=res["evidencias"]
        if evidence:
            tabs=st.tabs(["Resultados","Grafo da resposta","Evidências e fontes"])
            items=res["itens"]
            with tabs[0]:
                st.dataframe([{"Equipamento":it["nome"],
                    "Requisitos":requirement_text(it,res["rota"]["atributos"]),
                    "Dano":", ".join(NODES[d]["nome"] for d in it["danos"]),
                    "Estilos da equipe":", ".join(NODES[s]["nome"] for s in it["estilos"])}
                    for it in items],hide_index=True,use_container_width=True)
                st.caption("Nos requisitos, o valor do perfil aparece à esquerda e o mínimo à direita. Sem perfil, aparece só o mínimo.")
            with tabs[1]:
                focus=st.selectbox("Ver relações de",[i["id"] for i in items],format_func=lambda v:ITEMS[v]["nome"],key=f"g{turn}")
                components.html(graph_html(evidence,focus),height=438)
                st.caption("Azul: mínimo exigido. Coral: dano. Verde: curadoria. Arraste os nós e passe o cursor para ler os detalhes.")
            with tabs[2]:
                st.caption("Cada código E identifica uma aresta. Para curadoria, a ficha é a referência do item; a classificação é da equipe.")
                for key,row in evidence.items():
                    p=row["props"]
                    st.markdown(f"**{key} · {row['e']['nome']}**  ·  {phrase(row)}  \n"
                                f"{row['rel']}  ·  [Ficha do jogo na Wiki]({p['url_fonte']})  ·  {p['data_acesso']}")
        with st.expander("Como o sistema chegou à resposta?"):
            st.write("Intenção:",res["intencao"]," • Estado:",res["status"])
            if res["modelos"]:
                st.write("Modelos usados na consulta")
                st.json(res["modelos"])
            if res["rota"]:
                st.json(res["rota"])
            if res["consulta"]:
                st.caption("Cypher executado no Memgraph")
                st.code(res["consulta"],language="cypher")
                st.json(res["parametros"])
                if res["rota"].get("verificar"):
                    st.caption("Para uma primeira triagem, 99 mantém candidatos de atributos ausentes. A verificação final pede cada valor necessário.")
            if evidence:
                st.write("Contexto recuperado")
                st.code(res["contexto"],language="text",wrap_lines=True)
                st.write("Evidências compactadas para a API")
                st.json(res["contexto_api"], expanded=False)
                if res.get("opcoes"):
                    st.write("Ênfase escolhida pela API: "+", ".join(res["prioridades"]))
                    st.caption("Cada opção reúne os filtros do mesmo item. As referências dos mínimos vêm das relações de atributo do Memgraph.")
                    st.json(res["opcoes"],expanded=False)
                st.write("Plano de síntese conferido")
                st.json(res["plano"])

typed=st.chat_input("Pergunte sobre um item, seu perfil ou um tipo de dano…",max_chars=600,disabled=llm is None)
question=typed or picked
if question:
    with st.spinner("Consultando a API e verificando as relações no Memgraph…"):
        try:
            result=answer(question,profile,pref,state.previous,llm=llm)
        except ApiError as error:
            st.error(str(error))
            st.caption("A pergunta ficou sem resposta. Nenhuma recomendação foi adicionada ao histórico.")
            st.stop()
        except (DriverError,Neo4jError,OSError):
            st.error("Não consegui consultar o Memgraph. Confira o Docker e a carga do grafo.")
            st.code("docker compose up -d\npython -m src.load_graph")
            st.stop()
        else:
            state.turn+=1
            state.history=(state.history+[(state.turn,result)])[-6:]
            state.previous={"ids":[i["id"] for i in result["itens"]],"rota":result["rota"]}
if llm is None:
    st.subheader("Conecte uma API ao HunterGuide")
    st.write("No arquivo .env, preencha a linha da sua chave. Para Gemini, use GEMINI_API_KEY. Para Claude, ANTHROPIC_API_KEY. Depois, recarregue a configuração na lateral.")
    st.caption("O banco de consulta é o Memgraph. A chave fica somente no servidor Python.")
elif not state.history:
    st.subheader("Faça sua primeira consulta")
    st.write("Escolha um exemplo ou digite sua pergunta. Cada resposta com itens usa duas chamadas à API.")
    st.info("Exemplo: “Quais equipamentos de dano de fogo posso usar com PER 8 e ARC 8?”")
    st.caption("15 equipamentos  ·  4 atributos  ·  7 tipos de dano  ·  6 estilos de jogo")
for turn,data in state.history:
    show_result(data,turn,turn==state.turn)
