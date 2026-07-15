import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from database import get_session, init_db
from models import (
    Agendamento,
    AgendamentoCriar,
    AgendamentoRemarcar,
    StatusAgendamento,
)

MAX_TENTATIVAS_PROTOCOLO = 50


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="API de Agendamentos", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # desenvolvimento; restringir antes de ir a producao
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok"}

def _novo_protocolo() -> str:
    return f"{1000 + secrets.randbelow(9000)}"

def _buscar_ativo(protocolo: str, session: Session) -> Agendamento:
    agendamento = session.get(Agendamento, protocolo)
    if agendamento is None or agendamento.status == StatusAgendamento.CANCELADA:
        raise HTTPException(404, "Agendamento nao encontrado")
    return agendamento


@app.post("/agendamentos", status_code=201, response_model=Agendamento)
def criar_agendamento(dados: AgendamentoCriar, session: Session = Depends(get_session)):
    for _ in range(MAX_TENTATIVAS_PROTOCOLO):
        agendamento = Agendamento(protocolo=_novo_protocolo(), **dados.model_dump())
        session.add(agendamento)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            continue
        session.refresh(agendamento)
        return agendamento

    raise HTTPException(
        503, "Nao foi possivel gerar um protocolo livre. Tente novamente."
    )


@app.get("/agendamentos", response_model=list[Agendamento])
def listar_agendamentos(
    status: StatusAgendamento | None = Query(default=None),
    session: Session = Depends(get_session),
):
    consulta = select(Agendamento)
    if status is not None:
        consulta = consulta.where(Agendamento.status == status)
    return session.exec(consulta).all()


@app.get("/agendamentos/{protocolo}", response_model=Agendamento)
def buscar_agendamento(protocolo: str, session: Session = Depends(get_session)):
    agendamento = session.get(Agendamento, protocolo)
    if agendamento is None:
        raise HTTPException(404, "Agendamento nao encontrado")
    return agendamento


@app.patch("/agendamentos/{protocolo}/remarcar", response_model=Agendamento)
def remarcar_agendamento(
    protocolo: str,
    dados: AgendamentoRemarcar,
    session: Session = Depends(get_session),
):
    agendamento = _buscar_ativo(protocolo, session)
    agendamento.data = dados.data
    agendamento.horario = dados.horario
    agendamento.status = StatusAgendamento.REMARCADA
    session.add(agendamento)
    session.commit()
    session.refresh(agendamento)
    return agendamento


@app.patch("/agendamentos/{protocolo}/cancelar", response_model=Agendamento)
def cancelar_agendamento(protocolo: str, session: Session = Depends(get_session)):
    agendamento = _buscar_ativo(protocolo, session)
    agendamento.status = StatusAgendamento.CANCELADA
    session.add(agendamento)
    session.commit()
    session.refresh(agendamento)
    return agendamento
