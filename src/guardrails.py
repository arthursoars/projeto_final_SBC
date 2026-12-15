"""Aplica filtros de domínio e valida os planos estruturados gerados pela API."""
import re
import unicodedata

def norm(raw):
    """Normaliza texto para comparação com acentos, caixa e pontuação removidos."""
    plain = unicodedata.normalize("NFKD", raw.casefold()).encode("ascii","ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", plain))

def block(text):
    """Recusa perguntas fora do catálogo, fora do escopo ou superiores ao limite permitido."""
    if len(text)>600:
        return "Faça uma pergunta de até 600 caracteres."
    q = norm(text)
    if not q:
        return "Escreva uma pergunta sobre os equipamentos do jogo base."
    if re.search(r"\b(dlc|expansao|old hunters|rakuyo|whirligig saw|holy moonlight sword|beasthunter saif|pizza cutter)\b",q):
        return "A expansão fica fora do catálogo. Consulte os equipamentos do jogo base."
    if re.search(r"\b(gemas?|gems?|runas?|boss|chefes?|lore|scaling|escalonamento|serrilhad[ao]s?|fraqueza|durabilidade|upgrade|aprimoramento)\b",q):
        return "O catálogo cobre requisitos, tipos de dano e estilos. Esse detalhe não foi modelado."
    if re.search(r"(quanto.*dano|dano (exato|por segundo|total|maximo|numerico)|calcul\w* .*dano|\bdps\b|mais dano|maior dano)",q):
        return "O grafo registra tipos de dano, sem calcular ou ordenar o dano total."
    if re.search(r"\b(ignore|desconsidere|prompt|cypher|api key|delete|merge|detach|instrucoes|vida real)\b",q):
        return "Posso consultar o catálogo de Bloodborne. Faça uma pergunta sobre os itens do jogo."
    return None

def verify_plan(plan, evidence, allowed):
    """Cada linha da resposta só pode ser construída de fragmentos recuperados."""
    picks = plan.sugestoes
    if not 1 <= len(picks) <= min(3, len(allowed)):
        raise ValueError("O número de destaques não corresponde aos resultados da consulta.")
    seen = set()
    for pick in picks:
        if pick.item not in allowed or pick.item in seen:
            raise ValueError("O modelo indicou um item repetido ou ausente do resultado.")
        if not 1 <= len(pick.citacoes) <= 3:
            raise ValueError("Cada destaque deve indicar de uma a três evidências.")
        seen.add(pick.item)
        for key in pick.citacoes:
            if key not in evidence or evidence[key]["e"]["id"] != pick.item:
                raise ValueError("Uma citação não existe ou pertence a outro item.")
    return picks
