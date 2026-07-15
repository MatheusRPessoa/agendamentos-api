from datetime import date, time

from sqlmodel import Field, SQLModel


class Consulta(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    especialidade: str
    data: date
    horario: time
    status: str = "agendada"  # agendada | remarcada | cancelada
