# Vivía — Servicio de pagos (Stripe)

Microservicio de pagos para la app **Vivía**. Cobra el acceso **premium** ($250 MXN)
a los arrendadores mediante **Stripe** (tarjeta, OXXO y SPEI), en modo **sandbox/test**.

Construido con **FastAPI + PostgreSQL** siguiendo **arquitectura limpia**.

> 📄 Contexto e instrucciones para desarrollar: ver **`CLAUDE.md`**.
> 📄 Plan técnico completo: ver **`docs/plan.md`**.

## Arranque rápido

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # rellena tus llaves de Stripe (test)
docker compose up -d            # Postgres en localhost:5433
alembic revision --autogenerate -m "init schema"
alembic upgrade head
uvicorn app.main:app --reload --port 8010
```

- API docs (Swagger): http://localhost:8010/docs
- Health: http://localhost:8010/health
- Tests: `pytest`

## Endpoints principales

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/payments/checkout` | JWT (lessor) | Crea el checkout para `card` / `oxxo` / `spei` |
| GET | `/premium/me` | JWT (lessor) | Estado premium del usuario |
| POST | `/webhooks/stripe` | Firma Stripe | Recibe eventos de pago |
| GET | `/health` | — | Salud del servicio |

## Estructura

```
app/
  domain/          # entidades + puertos (puro Python)
  application/     # casos de uso
  infrastructure/  # SQLAlchemy, Stripe, notificador a Spring
  api/             # routers, schemas, DI
  core/            # config, seguridad (JWT), logging
```
