"""Rotas de agendamento e do pagamento do sinal.

O front manda só serviço, dia, horário, nome e e-mail.
Preço e sinal são calculados aqui, a partir do banco.
A listagem pública devolve só serviço, dia, horário e status:
nome e e-mail de cliente nunca vão para a fila pública.
"""
import sqlite3

from fastapi import APIRouter, HTTPException

from backend.database import conectar
from backend.schemas import NovoAgendamento
from backend.services import pagamento

router = APIRouter(tags=["Agendamentos"])


def _buscar_agendamento(banco, agendamento_id: int) -> dict:
    linha = banco.execute(
        """
        SELECT a.*, s.nome AS servico_nome
        FROM agendamentos a JOIN servicos s ON s.id = a.servico_id
        WHERE a.id = ?
        """,
        (agendamento_id,),
    ).fetchone()
    if linha is None:
        raise HTTPException(404, "Agendamento não encontrado.")
    return dict(linha)


@router.post("/agendamentos", status_code=201)
def criar_agendamento(dados: NovoAgendamento):
    with conectar() as banco:
        servico = banco.execute(
            "SELECT * FROM servicos WHERE id = ?", (dados.servico_id,)
        ).fetchone()
        if servico is None:
            raise HTTPException(422, "Serviço não existe.")

        ocupado = banco.execute(
            """
            SELECT id FROM agendamentos
            WHERE data = ? AND horario = ? AND status != 'pagamento_recusado'
            """,
            (dados.data, dados.horario),
        ).fetchone()
        if ocupado:
            raise HTTPException(409, "Esse horário já está ocupado. Escolha outro.")

        preco = servico["preco_centavos"]
        try:
            cursor = banco.execute(
                """
                INSERT INTO agendamentos
                    (nome_cliente, email_cliente, servico_id, data, horario,
                     preco_centavos, sinal_centavos)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dados.nome_cliente,
                    dados.email_cliente,
                    dados.servico_id,
                    dados.data,
                    dados.horario,
                    preco,
                    preco // 2,  # sinal de 50%, calculado no servidor
                ),
            )
        except sqlite3.IntegrityError:
            # Índice único pegou dois pedidos simultâneos no mesmo horário.
            raise HTTPException(409, "Esse horário já está ocupado. Escolha outro.")
        return _buscar_agendamento(banco, cursor.lastrowid)


@router.get("/agendamentos")
def listar_agendamentos():
    """Fila pública: só o que a tela usa, sem nome nem e-mail de cliente."""
    with conectar() as banco:
        return [dict(linha) for linha in banco.execute(
            """
            SELECT a.id, a.data, a.horario, a.status, s.nome AS servico_nome
            FROM agendamentos a JOIN servicos s ON s.id = a.servico_id
            ORDER BY a.id DESC
            """
        )]


@router.get("/agendamentos/{agendamento_id}")
def ver_agendamento(agendamento_id: int):
    """Consulta sem dado pessoal: serviço, dia, horário, valores e status."""
    with conectar() as banco:
        agendamento = _buscar_agendamento(banco, agendamento_id)
    return {
        chave: agendamento[chave]
        for chave in (
            "id", "servico_nome", "data", "horario",
            "preco_centavos", "sinal_centavos", "status",
        )
    }


@router.post("/agendamentos/{agendamento_id}/pagamento", status_code=201)
def pagar_sinal(agendamento_id: int):
    """Cria o Pix do sinal na gateway em sandbox e salva o retorno.

    Se já existe Pix pendente deste agendamento, devolve o mesmo em vez
    de criar outra cobrança a cada clique.
    """
    with conectar() as banco:
        agendamento = _buscar_agendamento(banco, agendamento_id)
        if agendamento["status"] == "confirmado":
            raise HTTPException(409, "Esse agendamento já está confirmado.")
        pendente = banco.execute(
            """
            SELECT * FROM pagamentos
            WHERE agendamento_id = ? AND gateway_id IS NOT NULL
              AND pix_copia_e_cola IS NOT NULL
              AND status NOT IN ('refused', 'rejected', 'cancelled', 'failed', 'erro')
            ORDER BY id DESC LIMIT 1
            """,
            (agendamento_id,),
        ).fetchone()
    if pendente is not None and agendamento["status"] == "aguardando_pagamento":
        simulado = str(pendente["gateway_id"]).startswith(("sandbox-simulado-", "mock-"))
        return {
            "agendamento_id": agendamento_id,
            "gateway_id": pendente["gateway_id"],
            "status": pendente["status"],
            "modo_pagamento": "sandbox-simulado" if simulado else "sandbox",
            "pix_copia_e_cola": pendente["pix_copia_e_cola"],
        }

    try:
        resultado = pagamento.criar_pagamento_pix(agendamento)
    except pagamento.GatewayError as erro:
        with conectar() as banco:
            banco.execute(
                "INSERT INTO pagamentos (agendamento_id, status, erro) VALUES (?, 'erro', ?)",
                (agendamento_id, str(erro)),
            )
            banco.execute(
                "UPDATE agendamentos SET status = 'erro_pagamento' WHERE id = ?",
                (agendamento_id,),
            )
        raise HTTPException(502, str(erro))

    with conectar() as banco:
        banco.execute(
            """
            INSERT INTO pagamentos (agendamento_id, gateway_id, status, pix_copia_e_cola)
            VALUES (?, ?, ?, ?)
            """,
            (
                agendamento_id,
                resultado["gateway_id"],
                resultado["status"],
                resultado["pix_copia_e_cola"],
            ),
        )
        banco.execute(
            "UPDATE agendamentos SET status = 'aguardando_pagamento' WHERE id = ?",
            (agendamento_id,),
        )
    return {"agendamento_id": agendamento_id, **resultado}


@router.get("/agendamentos/{agendamento_id}/pagamento")
def atualizar_status(agendamento_id: int):
    """Consulta a gateway e confirma o agendamento se o sinal foi pago."""
    with conectar() as banco:
        agendamento = _buscar_agendamento(banco, agendamento_id)
        ultimo = banco.execute(
            """
            SELECT * FROM pagamentos
            WHERE agendamento_id = ? AND gateway_id IS NOT NULL
            ORDER BY id DESC LIMIT 1
            """,
            (agendamento_id,),
        ).fetchone()

    if ultimo is None:
        return {"agendamento_id": agendamento_id, "status": agendamento["status"]}

    simulado = str(ultimo["gateway_id"]).startswith(("sandbox-simulado-", "mock-"))
    if agendamento["status"] == "confirmado":
        # Confirmado não rebaixa: status final fica final.
        return {
            "agendamento_id": agendamento_id,
            "status": "confirmado",
            "status_gateway": ultimo["status"],
            "modo_pagamento": "sandbox-simulado" if simulado else "sandbox",
            "pix_copia_e_cola": ultimo["pix_copia_e_cola"],
        }

    try:
        status_gateway = pagamento.consultar_pagamento(ultimo["gateway_id"])
    except pagamento.GatewayError as erro:
        raise HTTPException(502, str(erro))

    if status_gateway in ("paid", "approved", "completed"):
        novo_status = "confirmado"
    elif status_gateway in ("refused", "rejected", "cancelled", "failed"):
        novo_status = "pagamento_recusado"
    else:
        novo_status = "aguardando_pagamento"

    with conectar() as banco:
        banco.execute(
            "UPDATE pagamentos SET status = ? WHERE id = ?",
            (status_gateway, ultimo["id"]),
        )
        banco.execute(
            "UPDATE agendamentos SET status = ? WHERE id = ?",
            (novo_status, agendamento_id),
        )
    return {
        "agendamento_id": agendamento_id,
        "status": novo_status,
        "status_gateway": status_gateway,
        "modo_pagamento": "sandbox-simulado" if simulado else "sandbox",
        "pix_copia_e_cola": ultimo["pix_copia_e_cola"],
    }
