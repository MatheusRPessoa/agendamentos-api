from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from sqlmodel import Session, select

from database import get_session, init_db
from models import Consulta


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="API de Agendamentos", lifespan=lifespan)

@app.post("/consultas", status_code=201)
def criar_consulta(consulta: Consulta, session: Session = Depends(get_session)):
    session.add(consulta)
    session.commit()
    session.refresh(consulta)
    return consulta

@app.get("/consultas")
def listar_consultas(session: Session = Depends(get_session)):
    return session.exec(select(Consulta)).all()

@app.patch("/consultas/{consulta_id}")
def atualizar_consulta(
    consulta_id: int, dados: dict, session: Session = Depends(get_session)
):
    consulta = session.get(Consulta, consulta_id)
    if not consulta:
        raise HTTPException(404, "Consulta nao encontrada")
    for campo, valor in dados.items():
        setattr(consulta, campo, valor)
    session.commit()
    session.refresh(consulta)
    return consulta

@app.delete("/consultas/{consulta_id}", status_code=204)
def cancelar_consulta(consulta_id: int, session: Session = Depends(get_session)):
    consulta = session.get(Consulta, consulta_id)
    if not consulta:
        raise HTTPException(404, "Consulta nao encontrada")
    consulta.status = "cancelada"
    session.commit()
