"""Pagamento do sinal via Pix, integração com a Juntos Se Faz.

A Strive não forneceu token de staging neste desafio. Por isso:
- com token no .env, chama a gateway real em staging (sandbox);
- sem token, gera um Pix de sandbox simulado, identificado como
  simulado no código e na tela, para demonstrar o fluxo inteiro
  sem cobrar ninguém e sem fingir que houve teste real na gateway.
O token fica só no back-end, lido de variável de ambiente.
"""
import uuid

import httpx

from backend import config


class GatewayError(Exception):
    """Erro de comunicação ou de configuração da gateway."""


def _extrair_pix(resposta: dict) -> str | None:
    pix = resposta.get("pix") or {}
    return (
        resposta.get("pix_copia_e_cola")
        or resposta.get("qr_code")
        or pix.get("qr_code")
        or pix.get("copia_e_cola")
    )


def criar_pagamento_pix(agendamento: dict) -> dict:
    """Cria o pagamento do sinal e devolve id, status e Pix copia e cola."""
    if config.PAGAMENTO_MODO == "mock" or not config.JUNTOS_SE_FAZ_TOKEN:
        # Sandbox simulado: demonstra o fluxo sem token e sem cobrança.
        # O código e o modo dizem que é simulado, nunca um Pix real.
        return {
            "gateway_id": f"sandbox-simulado-{uuid.uuid4().hex[:12]}",
            "status": "pending",
            "modo_pagamento": "sandbox-simulado",
            "pix_copia_e_cola": (
                "00020126SANDBOX-SIMULADO-PIX-COPIA-E-COLA-"
                f"AGENDAMENTO-{agendamento['id']}-SEM-COBRANCA-REAL"
            ),
        }

    corpo = {
        "amount": agendamento["sinal_centavos"],
        "currency": "BRL",
        "payment_method": "pix",
        "description": f"Sinal agendamento #{agendamento['id']} - João Barbearia",
        "external_reference": str(agendamento["id"]),
        "customer": {
            "name": agendamento["nome_cliente"],
            "email": agendamento["email_cliente"],
        },
    }
    try:
        resposta = httpx.post(
            f"{config.JUNTOS_SE_FAZ_BASE_URL}/payments",
            json=corpo,
            headers={"Authorization": f"Bearer {config.JUNTOS_SE_FAZ_TOKEN}"},
            timeout=20,
        )
    except httpx.HTTPError as erro:
        raise GatewayError(f"Falha ao falar com a gateway: {erro}") from erro

    if resposta.status_code >= 400:
        raise GatewayError(
            f"Gateway recusou a criação do pagamento (HTTP {resposta.status_code})."
        )

    try:
        dados = resposta.json()
    except ValueError as erro:
        raise GatewayError("Gateway respondeu em formato inesperado.") from erro
    return {
        "gateway_id": str(dados.get("id", "")) or None,
        "status": dados.get("status", "pending"),
        "modo_pagamento": "sandbox",
        "pix_copia_e_cola": _extrair_pix(dados),
    }


def consultar_pagamento(gateway_id: str) -> str:
    """Consulta o status atual do pagamento na gateway."""
    if gateway_id.startswith(("sandbox-simulado-", "mock-")):
        return "pending"
    if not config.JUNTOS_SE_FAZ_TOKEN:
        raise GatewayError(
            "Token da gateway não configurado. Defina JUNTOS_SE_FAZ_API_TOKEN no .env."
        )
    try:
        resposta = httpx.get(
            f"{config.JUNTOS_SE_FAZ_BASE_URL}/payments/{gateway_id}",
            headers={"Authorization": f"Bearer {config.JUNTOS_SE_FAZ_TOKEN}"},
            timeout=20,
        )
    except httpx.HTTPError as erro:
        raise GatewayError(f"Falha ao falar com a gateway: {erro}") from erro

    if resposta.status_code >= 400:
        raise GatewayError(
            f"Gateway não retornou o pagamento (HTTP {resposta.status_code})."
        )
    try:
        return resposta.json().get("status", "pending")
    except ValueError as erro:
        raise GatewayError("Gateway respondeu em formato inesperado.") from erro
