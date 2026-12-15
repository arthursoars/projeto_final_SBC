"""Conexão breve via Bolt. Todos os valores são parâmetros, inclusive as listas."""
from contextlib import contextmanager
from neo4j import GraphDatabase
from .config import URI, AUTH

@contextmanager
def session():
    with GraphDatabase.driver(URI, auth=AUTH, encrypted=False, connection_timeout=4,
                              max_transaction_retry_time=0) as driver:
        with driver.session() as s:
            yield s

def execute(cypher, params=None):
    with session() as s:
        return s.run(cypher, params or {}).data()
