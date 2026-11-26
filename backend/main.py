from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from backend.verification import verificar_informacao

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

app = FastAPI(
    title="FARO API",
    description="Sistema de proteção informacional",
    version="1.0.0"
)


class Mensagem(BaseModel):
    mensagem: str = Field(min_length=3, max_length=5000)


@app.get("/api/status")
def status():
    return {
        "status": "online",
        "projeto": "FARO",
        "versao": "1.0.0"
    }



@app.post("/api/verificar")
def verificar(dados: Mensagem):
    mensagem = dados.mensagem.strip()

    if len(mensagem) < 3:
        raise HTTPException(
            status_code=400,
            detail="Digite uma informação para verificar."
        )

    try:
        return verificar_informacao(mensagem)

    except Exception as e:
        print("Tipo do erro:", type(e).__name__)
        print("Código HTTP:", getattr(e, "status_code", None))
        print("Código do erro:", getattr(e, "code", None))

        raise HTTPException(
            status_code=503,
            detail="Não foi possível realizar a investigação agora."
        )





app.mount(
    "/",
    StaticFiles(
        directory=str(BASE_DIR / "frontend"),
        html=True
    ),
    name="frontend"
)