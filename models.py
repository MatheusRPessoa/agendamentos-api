from datetime import date, datetime, time, timezone
from enum import Enum

from sqlmodel import Field, SQLModel


class TipoAgendamento(str, Enum):
    CONSULTA = "consulta"
    EXAME = "exame"


class StatusAgendamento(str, Enum):
    AGENDADA = "agendada"
    REMARCADA = "remarcada"
    CANCELADA = "cancelada"


def _agora() -> datetime:
    return datetime.now(timezone.utc)


class Agendamento(SQLModel, table=True):
    protocolo: str = Field(primary_key=True)
    tipo: TipoAgendamento
    detalhe: str
    data: date
    horario: time
    status: StatusAgendamento = StatusAgendamento.AGENDADA
    criado_em: datetime = Field(default_factory=_agora)


class AgendamentoCriar(SQLModel):
    tipo: TipoAgendamento
    detalhe: str
    data: date
    horario: time


class AgendamentoRemarcar(SQLModel):
    data: date
    horario: time
