from sentence_transformers import SentenceTransformer
from functools import lru_cache


@lru_cache(maxsize=1)
def carregar_modelo():
    return SentenceTransformer(
        "paraphrase-multilingual-MiniLM-L12-v2",
        device="cpu",
        local_files_only=True
    )


def calcular_similaridade(texto1, texto2):

    modelo = carregar_modelo()

    vetores = modelo.encode(
        [texto1, texto2],
        normalize_embeddings=True
    )

    similaridade = float(vetores[0] @ vetores[1])

    return max(0.0, min(1.0, similaridade))