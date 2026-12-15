"""Verifica uma chamada de interpretação sem mostrar a chave, sem depender do banco."""
import argparse
from src.llm import ApiError, PROVIDERS, get_client

def main():
    """Seleciona um provedor e verifica uma chamada curta de interpretação."""
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--provider",choices=PROVIDERS, help="Uma das chaves configuradas no .env.")
    args=ap.parse_args()
    try:
        client=get_client(args.provider)
        print(client.check())
    except ApiError as exc:
        ap.error(str(exc))

if __name__=="__main__":
    main()
