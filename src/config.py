"""Centraliza configuração, chaves de ambiente e estruturas do catálogo em memória."""
import json
import os
from pathlib import Path
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
def settings(path=None):
    """A cópia .env local tem precedência. Não injeta chaves em os.environ."""
    values = dotenv_values(path or ROOT / ".env", interpolate=False, encoding="utf-8-sig")
    return {**os.environ, **{k:v for k,v in values.items() if v and v.strip()}}

def _database():
    """Resolve endereço e autenticação do Memgraph a partir da configuração."""
    env = settings()
    return (env.get("MEMGRAPH_URI") or "bolt://127.0.0.1:7687",
            (env.get("MEMGRAPH_USER", ""), env.get("MEMGRAPH_PASSWORD", "")))

URI, AUTH = _database()
DATA = json.loads((ROOT / "data/bloodborne_kg.json").read_text(encoding="utf-8"))
NODES = {n["id"]: n for n in DATA["nodes"]}
ITEMS = {i: n for i, n in NODES.items() if n["label"] == "Equipamento"}
STYLES = {i: n for i, n in NODES.items() if n["label"] == "EstiloCombate"}
DAMAGE = {i: n for i, n in NODES.items() if n["label"] == "TipoDano"}
ATTRS = ("FOR", "PER", "MAT", "ARC")
TARGET = {"REQUER_ATRIBUTO": "Atributo", "CAUSA_DANO": "TipoDano", "ADEQUADO_A": "EstiloCombate"}
