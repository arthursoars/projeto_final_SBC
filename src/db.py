"""Conexão breve via Bolt. Todos os valores são parâmetros, inclusive as listas."""
from contextlib import contextmanager
from neo4j import GraphDatabase
from .config import URI, AUTH

@contextmanager
def session():
    """Cria uma sessão Bolt curta e fecha motorista e sessão ao terminar."""
    with GraphDatabase.driver(URI, auth=AUTH, encrypted=False, connection_timeout=4,
                              max_transaction_retry_time=0) as driver:
        with driver.session() as s:
            yield s

def execute(cypher, params=None):
    """Abre uma sessão curta e executa uma consulta Cypher com parâmetros."""
    with session() as s:
        return s.run(cypher, params or {}).data()
