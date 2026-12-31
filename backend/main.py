"""Ponto de entrada: API da barbearia e a tela de agendamento.

Swagger em /docs. Rode da raiz do projeto:
    python -m uvicorn backend.main:app --reload
Depois abra http://127.0.0.1:8000/ no navegador.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.database import criar_tabelas
from backend.routes import agendamentos, servicos

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(
    title="João Barbearia - Agendamento com sinal via Pix",
    description="Agende um serviço na João Barbearia e pague o sinal em Pix sandbox.",
)
criar_tabelas()

# A tela também funciona aberta pelo Live Server do VS Code (porta 5500)
# ou direto do arquivo: nesses casos o navegador pede a API nesta porta
# 8000, e o CORS libera essa conversa local. Só endereços locais entram.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["null"],
    allow_origin_regex=r"http://(127\.0\.0\.1|localhost)(:\d+)?",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(servicos.router)
app.include_router(agendamentos.router)
app.mount("/css", StaticFiles(directory=FRONTEND / "css"), name="css")
app.mount("/js", StaticFiles(directory=FRONTEND / "js"), name="js")


@app.get("/health", tags=["Sistema"])
def health():
    return {"status": "ok"}


@app.get("/favicon.svg", include_in_schema=False)
def favicon():
    return FileResponse(FRONTEND / "favicon.svg", media_type="image/svg+xml")


@app.get("/", include_in_schema=False)
def tela_inicial():
    return FileResponse(FRONTEND / "index.html")
