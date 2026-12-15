#!/usr/bin/env bash
# Execute com: bash iniciar_mac.sh
set -eu
cd "$(dirname "$0")"
umask 077

if [ ! -f .env ]; then
    cp .env.example .env
    chmod 600 .env
fi

if [ ! -x .venv/bin/python ]; then
    found=""
    for candidate in python3.12 python3.11 python3; do
        if "$candidate" -c 'import sys; assert sys.version_info[:2] in {(3,11),(3,12)}' 2>/dev/null; then
            found="$candidate"
            break
        fi
    done
    if [ -z "$found" ]; then
        echo "Instale o Python 3.12 para macOS em python.org, reabra o Terminal e tente novamente."
        exit 1
    fi
    "$found" -m venv .venv
fi
py=.venv/bin/python
if ! cmp -s requirements.txt .venv/hg-requisitos.txt || ! "$py" -c 'import httpx, streamlit, socksio, neo4j, pyvis, rapidfuzz, dotenv, pydantic' 2>/dev/null; then
    echo "Preparando os pacotes do HunterGuide…"
    "$py" -m pip install -r requirements.txt
    cp requirements.txt .venv/hg-requisitos.txt
fi

tem_chave() {
    "$py" -c 'from src.llm import available; raise SystemExit(not bool(available()))'
}
if ! tem_chave; then
    echo "No arquivo .env, preencha UMA linha, por exemplo GEMINI_API_KEY=, e salve com Command+S."
    echo "Para criar uma chave do Google: https://aistudio.google.com/apikey"
    if [ "$(uname -s)" = Darwin ]; then
        open -e .env || echo "Abra .env no VS Code."
    fi
    if [ -t 0 ]; then
        read -r -p "Depois de salvar o arquivo, volte aqui e aperte Enter (não cole a chave no Terminal). " resposta
    fi
    if ! tem_chave; then
        echo "Ainda não há chave. Salve o .env e execute bash iniciar_mac.sh de novo."
        exit 1
    fi
fi

# Se a instalação anterior já tem o grafo, reaproveite-a mesmo em outra pasta.
if ! "$py" - <<'PY' 2>/dev/null
from src.db import execute
rows = execute("MATCH (n:HunterGuide:Equipamento) RETURN count(n) AS total")
raise SystemExit(not rows[0]["total"])
PY
then
    if ! docker info >/dev/null 2>&1; then
        echo "Abra o Docker Desktop e aguarde Engine running. Depois, repita bash iniciar_mac.sh."
        exit 1
    fi
    docker compose up -d
    "$py" - <<'PY'
from src.db import execute
from neo4j.exceptions import DriverError, Neo4jError
import time
limit = time.monotonic() + 40
while True:
    try:
        execute("RETURN 1 AS pronto")
        break
    except (DriverError, Neo4jError, OSError):
        if time.monotonic() > limit:
            raise SystemExit("Memgraph não respondeu. Verifique docker compose ps e a porta 7687.")
        time.sleep(1)
PY
else
    echo "Encontrei o Memgraph do HunterGuide em execução."
fi
"$py" -m src.load_graph
echo "Abra http://127.0.0.1:8501 e clique em Testar API."
exec "$py" -m streamlit run src/app.py --server.port=8501
