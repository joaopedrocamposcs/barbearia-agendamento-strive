"""Validação de entrada com Pydantic. Dado inválido vira erro 422."""
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, field_validator, model_validator

from backend.database import HORARIOS


def _fuso_fortaleza():
    """Fuso da barbearia, sem quebrar no Windows.

    O Windows não traz a base de fusos do Python: sem o pacote tzdata,
    ZoneInfo levanta ZoneInfoNotFoundError e o confirmar agendamento
    vira erro 500, mesmo com a tela e os serviços carregando. Fortaleza
    é UTC-3 o ano inteiro, sem horário de verão, então o deslocamento
    fixo é o mesmo fuso quando a base não está instalada. O tzdata
    também está no requirements.txt, para o caminho completo.
    """
    try:
        return ZoneInfo("America/Fortaleza")
    except ZoneInfoNotFoundError:
        return timezone(timedelta(hours=-3), "America/Fortaleza")


FUSO_FORTALEZA = _fuso_fortaleza()


class NovoAgendamento(BaseModel):
    nome_cliente: str
    email_cliente: str
    servico_id: int
    data: str  # AAAA-MM-DD
    horario: str

    @field_validator("nome_cliente")
    @classmethod
    def nome_valido(cls, valor: str) -> str:
        valor = valor.strip()
        if len(valor) < 2 or len(valor) > 120:
            raise ValueError("Informe seu nome (até 120 caracteres).")
        return valor

    @field_validator("email_cliente")
    @classmethod
    def email_valido(cls, valor: str) -> str:
        valor = valor.strip().lower()
        if len(valor) > 254 or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", valor):
            raise ValueError("Informe um e-mail válido.")
        return valor

    @field_validator("data")
    @classmethod
    def data_valida(cls, valor: str) -> str:
        try:
            dia = date.fromisoformat(valor)
        except ValueError:
            raise ValueError("Data inválida. Use AAAA-MM-DD.")
        if dia < datetime.now(FUSO_FORTALEZA).date():
            raise ValueError("Escolha um dia de hoje em diante.")
        return dia.isoformat()  # formato único AAAA-MM-DD no banco e na tela

    @field_validator("horario")
    @classmethod
    def horario_valido(cls, valor: str) -> str:
        if valor not in HORARIOS:
            raise ValueError("Escolha um dos horários da barbearia.")
        return valor


    @model_validator(mode="after")
    def horario_nao_passou(self):
        """Hoje, horário que já passou não pode ser reservado."""
        hoje = datetime.now(FUSO_FORTALEZA)
        if self.data == hoje.date().isoformat():
            agora = hoje.strftime("%H:%M")
            if self.horario <= agora:
                raise ValueError("Esse horário de hoje já passou. Escolha outro.")
        return self
