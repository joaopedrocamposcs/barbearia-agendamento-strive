"""Banco de dados SQLite: serviços, agendamentos e pagamentos.

Preços ficam em centavos para não ter erro de arredondamento com dinheiro.
O sinal é metade do preço do serviço, calculado no servidor.
"""
import sqlite3
from contextlib import contextmanager

from backend import config

# nome, preço em centavos, duração em minutos
# Serviços da João Barbearia, todos no ciclo de 40 minutos.
SERVICOS = [
    ("Corte Social / Degradê", 4500, 40),
    ("Barba Terapia com Toalha Quente", 3500, 40),
    ("Combo Completo: Cabelo + Barba", 7000, 40),
    ("Corte Infantil / Acabamento", 3500, 40),
]

# Grade de 40 em 40 minutos, com pausa no almoço.
HORARIOS = [
    "08:00", "08:40", "09:20", "10:00", "10:40", "11:20",
    "13:20", "14:00", "14:40", "15:20", "16:00", "16:40",
    "17:20", "18:00", "18:40",
]


@contextmanager
def conectar():
    conexao = sqlite3.connect(config.DATABASE_PATH)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    try:
        yield conexao
        conexao.commit()
    finally:
        conexao.close()


def criar_tabelas() -> None:
    with conectar() as banco:
        banco.executescript(
            """
            CREATE TABLE IF NOT EXISTS servicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                preco_centavos INTEGER NOT NULL,
                duracao_minutos INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS agendamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome_cliente TEXT NOT NULL,
                email_cliente TEXT NOT NULL,
                servico_id INTEGER NOT NULL REFERENCES servicos(id),
                data TEXT NOT NULL,
                horario TEXT NOT NULL,
                preco_centavos INTEGER NOT NULL,
                sinal_centavos INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'aguardando_pagamento',
                criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS pagamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agendamento_id INTEGER NOT NULL REFERENCES agendamentos(id),
                gateway_id TEXT,
                status TEXT NOT NULL,
                pix_copia_e_cola TEXT,
                erro TEXT,
                criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        # Trava contra dois agendamentos no mesmo horário (corrida entre
        # pedidos simultâneos). Só cria se não houver duplicado antigo.
        duplicado = banco.execute(
            """
            SELECT 1 FROM agendamentos
            WHERE status != 'pagamento_recusado'
            GROUP BY data, horario HAVING COUNT(*) > 1 LIMIT 1
            """
        ).fetchone()
        if duplicado is None:
            banco.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS idx_agendamento_horario
                ON agendamentos (data, horario)
                WHERE status != 'pagamento_recusado'
                """
            )
        total = banco.execute("SELECT COUNT(*) FROM servicos").fetchone()[0]
        if total == 0:
            banco.executemany(
                "INSERT INTO servicos (nome, preco_centavos, duracao_minutos) VALUES (?, ?, ?)",
                SERVICOS,
            )
