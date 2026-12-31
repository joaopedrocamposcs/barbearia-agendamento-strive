"""Rota dos serviços da barbearia."""
from fastapi import APIRouter

from backend.database import HORARIOS, conectar

router = APIRouter(tags=["Serviços"])


@router.get("/servicos")
def listar_servicos():
    """Lista serviços com preço e sinal, e os horários de atendimento."""
    with conectar() as banco:
        servicos = [dict(linha) for linha in banco.execute(
            "SELECT id, nome, preco_centavos, duracao_minutos FROM servicos ORDER BY id"
        )]
    for servico in servicos:
        servico["sinal_centavos"] = servico["preco_centavos"] // 2
    return {"servicos": servicos, "horarios": HORARIOS}
