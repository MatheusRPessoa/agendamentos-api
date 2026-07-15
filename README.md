# API de Agendamentos

Camada de persistência de um chatbot de agendamento de consultas e exames
(Amazon Lex + Lambda de fulfillment em Node.js). A API não tem interface: seu
único cliente é a Lambda, que a consome via HTTP.

**Stack:** FastAPI · SQLModel · PostgreSQL (SQLite no desenvolvimento local)

## Contrato

O contrato abaixo é consumido pela Lambda. Rotas, status codes e nomes de campo
não podem mudar sem alterar a Lambda junto.

| Método | Rota | Retorno |
|---|---|---|
| `POST` | `/agendamentos` | `201` com o agendamento criado |
| `GET` | `/agendamentos` | `200` com a lista; aceita `?status=agendada\|remarcada\|cancelada` |
| `GET` | `/agendamentos/{protocolo}` | `200`, ou `404` se não existir |
| `PATCH` | `/agendamentos/{protocolo}/remarcar` | `200` com o agendamento atualizado |
| `PATCH` | `/agendamentos/{protocolo}/cancelar` | `200` com o agendamento atualizado |
| `GET` | `/health` | `200 {"status": "ok"}` — não toca no banco |

### Corpo do POST

```json
{ "tipo": "consulta", "detalhe": "cardiologia", "data": "2026-07-20", "horario": "14:30" }
```

- `tipo` aceita apenas `consulta` ou `exame`; qualquer outro valor retorna `422`.
- `data` no formato `YYYY-MM-DD` e `horario` no formato `HH:MM` — é como os slots
  `AMAZON.Date` e `AMAZON.Time` do Lex entregam os valores.
- `protocolo` **não** é enviado: a API gera uma string numérica de 4 dígitos,
  única, e a devolve na resposta junto de `status: "agendada"` e `criado_em`.

### Regras de negócio

- `remarcar` atualiza data e horário e muda o status para `remarcada`.
- `cancelar` muda o status para `cancelada`; o registro não é apagado.
- Um agendamento cancelado deixa de existir para efeito de escrita: remarcar ou
  cancelar de novo retorna `404`, igual a um protocolo inexistente.

## Desenvolvimento local

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m uvicorn main:app --reload
```

Sem `DATABASE_URL` a API usa SQLite (`agendamentos.db`), criado automaticamente
no primeiro startup. Documentação interativa em <http://localhost:8000/docs>.

### Testes

```bash
.venv/bin/python -m pytest -q
```

A suíte cobre os sete casos do contrato e roda em SQLite na memória.

### Rodando contra PostgreSQL

Os testes rodam em SQLite e não exercitam o driver do Postgres. Antes de um
deploy, vale subir a API contra um Postgres real:

```bash
docker run -d --name pg-agendamentos \
  -e POSTGRES_PASSWORD=dev -e POSTGRES_DB=agendamentos \
  -p 5434:5432 postgres:16

DATABASE_URL="postgresql://postgres:dev@localhost:5434/agendamentos" \
  .venv/bin/python -m uvicorn main:app --port 8000
```

A porta do host (`5434` acima) precisa estar livre — escolha outra se necessário,
e ajuste a `DATABASE_URL`. Um `201` no `POST /agendamentos` confirma driver,
conexão e criação das tabelas.

> **Atenção:** um `201` no Swagger não prova em qual banco o dado caiu. Se houver
> um uvicorn antigo ocupando a porta, o novo processo morre e você acaba testando
> contra o servidor anterior sem perceber. Confirme no destino:
> ```bash
> docker exec pg-agendamentos psql -U postgres -d agendamentos \
>   -c "SELECT protocolo, status FROM agendamento;"
> ```

## Configuração

| Variável | Padrão | Descrição |
|---|---|---|
| `DATABASE_URL` | `sqlite:///agendamentos.db` | Connection string. Os prefixos `postgres://` e `postgresql://` são normalizados para `postgresql+psycopg://` no [`database.py`](database.py), porque o SQLAlchemy 2.x não aceita o primeiro e resolve o segundo para o psycopg2, que não é o driver deste projeto. |
| `PORT` | `8000` | Injetada pela plataforma de deploy. |

As tabelas são criadas no startup pelo `create_all`, via lifespan — um banco
vazio não precisa de nenhum passo manual. Não há migrations; para mudanças de
schema neste estágio, recriar o banco.

## Deploy (Railway)

1. Suba o repositório para o GitHub.
2. No Railway: **New Project → Deploy from GitHub repo**. O primeiro build sobe
   sem banco — esperado.
3. **New → Database → Add PostgreSQL**, que cria um serviço chamado `Postgres`.
4. No serviço da API, em **Variables**, adicione a referência ao banco. Criar o
   Postgres não injeta a variável sozinho:
   ```
   DATABASE_URL = ${{Postgres.DATABASE_URL}}
   ```
5. O redeploy dispara ao salvar. A URL pública sai em
   **Settings → Networking → Generate Domain**.
6. Aponte a env var `API_URL` da Lambda para essa URL, sem barra no final.

O `PORT` é injetado pela plataforma; não crie a variável manualmente. O
[`railway.toml`](railway.toml) define o start command e o healthcheck em
`/health`, e o [`.python-version`](.python-version) fixa o Python em 3.12 para
produção não divergir do ambiente de desenvolvimento.

## Estado atual

A API **não tem autenticação**. Publicada numa URL pública, qualquer um lista a
base inteira pelo `GET /agendamentos` e, como o espaço de protocolos tem só
10.000 valores, consegue enumerá-lo e cancelar agendamentos alheios. Enquanto
estiver assim, não use com dado real de paciente — o protocolo curto funciona
como referência para o usuário do bot, mas não como autorização.
