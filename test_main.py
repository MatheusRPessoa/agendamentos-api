from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from database import get_session
from main import app

DATA = (date.today() + timedelta(days=30)).isoformat()
NOVA_DATA = (date.today() + timedelta(days=45)).isoformat()

AGENDAMENTO_VALIDO = {
    "tipo": "consulta",
    "detalhe": "cardiologia",
    "data": DATA,
    "horario": "14:30",
}


@pytest.fixture(name="client")
def client_fixture():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def get_session_override():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_session_override

    yield TestClient(app)
    app.dependency_overrides.clear()


def criar(client, **campos):
    resposta = client.post("/agendamentos", json={**AGENDAMENTO_VALIDO, **campos})
    assert resposta.status_code == 201
    return resposta.json()["protocolo"]


def test_post_valido_retorna_201_com_protocolo_de_4_digitos(client):
    resposta = client.post("/agendamentos", json=AGENDAMENTO_VALIDO)

    assert resposta.status_code == 201
    corpo = resposta.json()
    protocolo = corpo["protocolo"]
    assert isinstance(protocolo, str)
    assert len(protocolo) == 4
    assert protocolo.isdigit()
    assert corpo["status"] == "agendada"
    assert corpo["criado_em"] is not None


def test_post_com_tipo_invalido_nao_retorna_201(client):
    resposta = client.post(
        "/agendamentos", json={**AGENDAMENTO_VALIDO, "tipo": "cirurgia"}
    )

    assert resposta.status_code == 422


def test_post_com_data_no_passado_nao_retorna_201(client):
    ontem = (date.today() - timedelta(days=1)).isoformat()

    resposta = client.post("/agendamentos", json={**AGENDAMENTO_VALIDO, "data": ontem})

    assert resposta.status_code == 422


def test_remarcar_para_data_no_passado_nao_retorna_200(client):
    protocolo = criar(client)
    ontem = (date.today() - timedelta(days=1)).isoformat()

    resposta = client.patch(
        f"/agendamentos/{protocolo}/remarcar",
        json={"data": ontem, "horario": "09:15"},
    )

    assert resposta.status_code == 422


def test_get_protocolo_inexistente_retorna_404(client):
    assert client.get("/agendamentos/9999").status_code == 404


def test_remarcar_protocolo_valido(client):
    protocolo = criar(client)

    resposta = client.patch(
        f"/agendamentos/{protocolo}/remarcar",
        json={"data": NOVA_DATA, "horario": "09:15"},
    )

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["status"] == "remarcada"
    assert corpo["data"] == NOVA_DATA
    assert corpo["horario"].startswith("09:15")


def test_cancelar_retorna_200_com_status_cancelada(client):
    protocolo = criar(client)

    resposta = client.patch(f"/agendamentos/{protocolo}/cancelar")

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "cancelada"


def test_cancelar_duas_vezes_retorna_404(client):
    protocolo = criar(client)

    assert client.patch(f"/agendamentos/{protocolo}/cancelar").status_code == 200
    assert client.patch(f"/agendamentos/{protocolo}/cancelar").status_code == 404


def test_remarcar_agendamento_cancelado_retorna_404(client):
    protocolo = criar(client)
    client.patch(f"/agendamentos/{protocolo}/cancelar")

    resposta = client.patch(
        f"/agendamentos/{protocolo}/remarcar",
        json={"data": NOVA_DATA, "horario": "09:15"},
    )

    assert resposta.status_code == 404


def test_listar_filtra_por_status(client):
    criar(client)
    cancelado = criar(client, detalhe="ortopedia")
    client.patch(f"/agendamentos/{cancelado}/cancelar")

    ativos = client.get("/agendamentos", params={"status": "agendada"}).json()
    cancelados = client.get("/agendamentos", params={"status": "cancelada"}).json()

    assert [a["protocolo"] for a in cancelados] == [cancelado]
    assert cancelado not in [a["protocolo"] for a in ativos]
    assert len(client.get("/agendamentos").json()) == 2
