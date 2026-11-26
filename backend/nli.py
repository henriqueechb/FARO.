import torch
from functools import lru_cache
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification
)

MODELO = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"


@lru_cache(maxsize=1)
def carregar_modelo_nli():

    tokenizer = AutoTokenizer.from_pretrained(MODELO)

    modelo = AutoModelForSequenceClassification.from_pretrained(
        MODELO
    )

    modelo.eval()

    return tokenizer, modelo


def analisar_relacao(texto1, texto2):

    tokenizer, modelo = carregar_modelo_nli()

    entradas = tokenizer(
        texto1,
        texto2,
        return_tensors="pt",
        truncation=True,
        max_length=512
    )

    with torch.no_grad():
        saida = modelo(**entradas)

    probabilidades = torch.softmax(
        saida.logits[0], dim=0
    )

    resultados = {
        modelo.config.id2label[i]: round(
            float(valor), 4
        )
        for i, valor in enumerate(probabilidades)
    }

    return resultados