"""Testes da API com pagamento simulado. Nenhum teste chama a gateway real."""
import os
import tempfile
from datetime import date, timedelta

os.environ["PAGAMENTO_MODO"] = "mock"
os.environ["DATABASE_PATH"] = os.path.join(tempfile.mkdtemp(), "teste.db")

from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app  # noqa: E402

cliente = TestClient(app)
AMANHA = (date.today() + timedelta(days=1)).isoformat()


def agendar(horario="08:40", email="joao@email.com", servico_id=1):
    return cliente.post("/agendamentos", json={
        "nome_cliente": "João",
        "email_cliente": email,
        "servico_id": servico_id,
        "data": AMANHA,
        "horario": horario,
    })


def test_servicos_com_sinal():
    resposta = cliente.get("/servicos")
    assert resposta.status_code == 200
    servicos = resposta.json()["servicos"]
    assert servicos[0]["nome"] == "Corte Social / Degradê"
    assert servicos[0]["preco_centavos"] == 4500
    assert servicos[0]["sinal_centavos"] == 2250


def test_cria_agendamento_com_sinal_calculado_no_servidor():
    resposta = agendar()
    assert resposta.status_code == 201
    dados = resposta.json()
    assert dados["preco_centavos"] == 4500
    assert dados["sinal_centavos"] == 2250
    assert dados["status"] == "aguardando_pagamento"


def test_horario_ocupado_da_409():
    assert agendar(horario="09:20").status_code == 201
    assert agendar(horario="09:20").status_code == 409


def test_email_invalido_da_422():
    assert agendar(horario="10:00", email="sem-arroba").status_code == 422


def test_servico_inexistente_da_422():
    assert agendar(horario="10:40", servico_id=999).status_code == 422


def test_agendamento_inexistente_da_404():
    assert cliente.get("/agendamentos/9999").status_code == 404


def test_fluxo_pagamento_simulado():
    agendamento = agendar(horario="13:20").json()
    pagamento = cliente.post(f"/agendamentos/{agendamento['id']}/pagamento")
    assert pagamento.status_code == 201
    assert pagamento.json()["pix_copia_e_cola"]

    status = cliente.get(f"/agendamentos/{agendamento['id']}/pagamento")
    assert status.status_code == 200
    assert status.json()["status"] == "aguardando_pagamento"


def test_sandbox_sem_token_e_simulado_e_identificado(monkeypatch):
    from backend import config
    from backend.services import pagamento

    monkeypatch.setattr(config, "PAGAMENTO_MODO", "sandbox")
    monkeypatch.setattr(config, "JUNTOS_SE_FAZ_TOKEN", "")
    resultado = pagamento.criar_pagamento_pix(
        {"id": 99, "sinal_centavos": 2250,
         "nome_cliente": "João", "email_cliente": "joao@email.com"}
    )
    assert resultado["modo_pagamento"] == "sandbox-simulado"
    assert "SANDBOX-SIMULADO" in resultado["pix_copia_e_cola"]
    assert pagamento.consultar_pagamento(resultado["gateway_id"]) == "pending"
