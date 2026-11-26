
import json
import unicodedata
import re
from pathlib import Path
from difflib import SequenceMatcher
from backend.semantic import calcular_similaridade
from backend.nli import analisar_relacao


BASE_DIR = Path(__file__).resolve().parent.parent
ARQUIVO = BASE_DIR / "database" / "checagens.json"


def normalizar(texto):
    texto = texto.lower()
    texto = unicodedata.normalize("NFKD", texto)

    texto = "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )

    texto = re.sub(r"[^\w\s]", " ", texto)

    return " ".join(texto.split())


def carregar_checagens():
    with open(ARQUIVO, "r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def resultado_inconclusivo(
    explicacao,
    similaridade=0,
    metodo="Base local FARO"
):
    return {
        "classificacao": "Inconclusiva",
        "explicacao": explicacao,
        "rastro": "Não identificado.",
        "fontes": [],
        "similaridade": round(similaridade * 100, 2),
        "revisado": False,
        "metodo": metodo
    }


def resultado_checagem(checagem, similaridade, metodo):

    revisado = checagem.get("revisado", False)

    return {
        "classificacao": (
            checagem["classificacao"]
            if revisado else "Inconclusiva"
        ),
        "explicacao": (
            checagem["explicacao"]
            if revisado else
            "Encontramos uma informação cadastrada, "
            "mas ela ainda precisa ser revisada."
        ),
        "rastro": checagem.get(
            "rastro", "Não identificado."
        ),
        "fontes": checagem.get("fontes", []),
        "similaridade": round(similaridade * 100, 2),
        "revisado": revisado,
        "metodo": metodo
    }


def verificar_informacao(mensagem):

    mensagem_normalizada = normalizar(mensagem)

    if not mensagem_normalizada:
        return resultado_inconclusivo(
            "Digite uma informação para verificar."
        )

    checagens = carregar_checagens()
    correspondencias = []
    candidatos = []

    # ETAPA 1: Correspondência exata

    for checagem in checagens:

        frases = [
            checagem["afirmacao"],
            *checagem.get("variacoes", [])
        ]

        for frase in frases:

            candidatos.append((frase, checagem))

            if mensagem_normalizada == normalizar(frase):

                if checagem not in correspondencias:
                    correspondencias.append(checagem)

    if len(correspondencias) > 1:

        return resultado_inconclusivo(
            "Encontramos checagens conflitantes. "
            "Essa informação precisa de uma nova análise.",
            1
        )

    if len(correspondencias) == 1:

        return resultado_checagem(
            correspondencias[0],
            1,
            "Base local FARO"
        )

    # ETAPA 2: Similaridade textual e semântica

    relacionados = []
    ia_disponivel = True

    for frase, checagem in candidatos:

        similaridade_textual = SequenceMatcher(
            None,
            mensagem_normalizada,
            normalizar(frase)
        ).ratio()

        similaridade_semantica = 0

        if ia_disponivel:

            try:

                similaridade_semantica = calcular_similaridade(
                    mensagem,
                    frase
                )

            except Exception as erro:

                print(
                    "Erro na IA semântica:",
                    type(erro).__name__
                )

                ia_disponivel = False

        relacionada = (
            similaridade_semantica >= 0.65
            or similaridade_textual >= 0.55
        )

        similaridade = max(
            similaridade_textual,
            similaridade_semantica
        )

        if relacionada:

            relacionados.append({
                "frase": frase,
                "checagem": checagem,
                "similaridade": similaridade
            })

    relacionados.sort(
        key=lambda item: item["similaridade"],
        reverse=True
    )

    # ETAPA 3: Sem evidências relacionadas

    if not relacionados:

        return resultado_inconclusivo(
            "Ainda não encontramos evidências suficientes "
            "em nossa base para verificar essa informação.",
            metodo="Busca local FARO"
        )

    # ETAPA 4: Análise de significado com NLI

    equivalentes = []
    contradicoes = []

    nli_disponivel = True

    # Limita o processamento para o MVP

    for candidato in relacionados[:5]:

        frase = candidato["frase"]

        try:

            direta = analisar_relacao(
                mensagem,
                frase
            )

            inversa = analisar_relacao(
                frase,
                mensagem
            )

            # Verifica implicação nas duas direções

            equivalencia = min(
                direta.get("entailment", 0),
                inversa.get("entailment", 0)
            )

            contradicao = max(
                direta.get("contradiction", 0),
                inversa.get("contradiction", 0)
            )

            if equivalencia >= 0.95:

                equivalentes.append(candidato)

            elif contradicao >= 0.90:

                contradicoes.append(candidato)

        except Exception as erro:

            print(
                "Erro no NLI:",
                type(erro).__name__
            )

            nli_disponivel = False
            break

    # ETAPA 5: Apresenta uma checagem equivalente

    if equivalentes and nli_disponivel:

        classificacoes = {
            item["checagem"]["classificacao"]
            for item in equivalentes
            if item["checagem"].get("revisado", False)
        }

        if len(classificacoes) > 1:

            return resultado_inconclusivo(
                "Encontramos checagens conflitantes. "
                "É necessária uma nova análise."
            )

        melhor = equivalentes[0]
        checagem = melhor["checagem"]

        # O NLI sugere equivalência, mas não substitui
        # uma revisão da afirmação enviada pelo usuário.

        return {
            "classificacao": "Inconclusiva",
            "explicacao": (
                "Encontramos uma checagem com significado "
                "muito semelhante à sua mensagem. "
                "Veja o resultado da checagem relacionada: "
                + (
                    checagem["classificacao"] + ". "
                    + checagem["explicacao"]
                    if checagem.get("revisado", False)
                    else "Essa checagem ainda precisa de revisão."
                )
            ),
            "rastro": "Origem da mensagem não confirmada.",
            "fontes": checagem.get("fontes", []),
            "similaridade": round(
                melhor["similaridade"] * 100, 2
            ),
            "revisado": False,
            "metodo": "IA semântica + NLI FARO"
        }

    # ETAPA 6: Detecta afirmações contraditórias

    if contradicoes and nli_disponivel:

        melhor = contradicoes[0]

        return {
            "classificacao": "Inconclusiva",
            "explicacao": (
                "Sua mensagem parece contradizer uma "
                "afirmação presente em nossa base. "
                "Isso não significa que ela seja falsa. "
                "Consulte as fontes para entender o assunto."
            ),
            "rastro": "Origem da mensagem não confirmada.",
            "fontes": melhor["checagem"].get("fontes", []),
            "similaridade": round(
                melhor["similaridade"] * 100, 2
            ),
            "revisado": False,
            "metodo": "Análise de contradição NLI FARO"
        }

    # ETAPA 7: Evidências relacionadas, sem conclusão

    melhor = relacionados[0]

    return {
        "classificacao": "Inconclusiva",
        "explicacao": (
            "Encontramos uma checagem relacionada "
            "com a sua mensagem, mas ainda não podemos "
            "confirmar que possuem o mesmo significado. "
            "Consulte as fontes abaixo."
        ),
        "rastro": "Origem da mensagem não confirmada.",
        "fontes": melhor["checagem"].get("fontes", []),
        "similaridade": round(
            melhor["similaridade"] * 100, 2
        ),
        "revisado": False,
        "metodo": "Busca por similaridade FARO"
    }
