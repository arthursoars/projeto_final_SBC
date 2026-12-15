"""Avaliação reproduzível: python -m scripts.run_evaluation --api"""
import sys, json, argparse, re, time
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.config import ROOT, DATA
from src.rag_pipeline import answer
from src.llm import ApiError, get_client, PROVIDERS

CASES=json.loads((ROOT/"data/eval_questions.json").read_text(encoding="utf8"))

def score(q,res):
    """Compara intenção, conjunto, mínimos, citações e procedência de um caso."""
    items=res["itens"]
    ev=res["evidencias"]
    profile=res["rota"].get("atributos",{})
    ids=[i["id"] for i in items]
    refs=re.findall(r"\[(E\d+)\]",res["resposta"])
    expected={(e["origem"],e["tipo"],e["destino"]) for e in DATA["edges"] if e["origem"] in q["itens"]}
    actual={(e["e"]["id"],e["rel"],e["n"]["id"]) for e in ev.values()}
    requirements=all(profile.get(a,0)>=v for item in items for a,v in item["requisitos"].items())
    if not res["rota"].get("verificar"):
        requirements=True
    focus={"Q3":"rapido","Q4":"pesado","Q5":"rapido","Q6":"alcance"}
    structural=bool(ids)==bool(refs) and all(k in ev for k in refs) and expected==actual
    if q["id"] in focus:
        structural &= all(focus[q["id"]] in i["estilos"] for i in items)
    return {"intencao":q["intencao"]==res["intencao"],"status":q["status"]==res["status"],
            "conjunto_exato":sorted(ids)==sorted(q["itens"]),"minimos":requirements,
            "vinculos_e_citacoes":structural,
            "proveniencia":all(e["props"].get("url_fonte") and e["props"].get("data_acesso")
                  and (e["props"].get("justificativa") if e["rel"]=="ADEQUADO_A"
                       else e["props"]["tipo_conhecimento"]=="fato_jogo") for e in ev.values()),
            "bloqueio":q["status"]!="fora_de_escopo" or not res["consulta"]}

def evaluate(llm,pause=0):
    """Executa todos os casos de referência e registra aprovação ou falha."""
    records=[]
    for index,case in enumerate(CASES):
        if index and pause and case["status"]!="fora_de_escopo":
            time.sleep(pause)
        result=answer(case["pergunta"],llm=llm)
        tests=score(case,result)
        if case["status"]=="ok":
            tests["sintese_api"]=result["api_ok"] and set(result["modelos"])=={"interpretacao","sintese"}
        records.append({"id":case["id"],"pergunta":case["pergunta"],"criterio":case["criterio"],
            "esperados":case["itens"],"obtidos":[i["id"] for i in result["itens"]],
            "intencao":result["intencao"],"status":result["status"],"testes":tests,
            "aprovado":all(tests.values()),"resposta":result["resposta"],"geracao":result["geracao"],
            "modelos":result["modelos"],"evidencias":result["contexto"].splitlines()})
    return {"data_utc":datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "backend":"memgraph","provedor":llm.provider,"modelo_solicitado":llm.model,
            "aprovados":sum(int(r["aprovado"]) for r in records),"total":len(records),
            "limite":"Critérios estruturais; leia as justificativas para julgar a qualidade textual.",
            "casos":records}

def main():
    """Lê argumentos da avaliação e grava o relatório do provedor selecionado."""
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--api",action="store_true",required=True,
                    help="Fazer chamadas reais à API escolhida. Pode cobrar ou consumir cota.")
    ap.add_argument("--provider",choices=PROVIDERS,help="Selecionar uma das chaves do arquivo .env.")
    ap.add_argument("--intervalo",type=int,default=0,choices=range(0,61),metavar="0-60",
                    help="Segundos entre perguntas, para contas com limites baixos.")
    args=ap.parse_args()
    try:
        llm=get_client(args.provider)
        print("Memgraph + API:",llm.label,flush=True)
        report=evaluate(llm,args.intervalo)
    except ApiError as err:
        ap.error(str(err))
    path=ROOT/"results"/("evaluation_results_"+llm.provider.lower()+".json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for result in report["casos"]:
        fails=[k for k,v in result["testes"].items() if not v]
        print(result["id"],"OK" if not fails else "Falha: "+str(fails),result["obtidos"])
    print(f"{report['aprovados']}/{report['total']} · {path}")
    if report["aprovados"]<report["total"]:
        raise SystemExit(1)

if __name__=="__main__":
    main()
