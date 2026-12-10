# Docker Quick-Start

The full server-side stack (backend, frontend, PostgreSQL, Mosquitto) runs with a single command.

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running

---

## Step 1 — Generate Mosquitto password file

The broker requires authentication. Generate hashed passwords using a temporary Docker container (no local Mosquitto installation needed).

Run these two commands from the project root, replacing the passwords with your own:

```bash
# Add the backend server user
docker run --rm -v "${PWD}/mosquitto:/mosquitto/config" eclipse-mosquitto:2 \
  mosquitto_passwd -b /mosquitto/config/passwd server YOUR_SERVER_PASSWORD

# Add the Raspberry Pi user
docker run --rm -v "${PWD}/mosquitto:/mosquitto/config" eclipse-mosquitto:2 \
  mosquitto_passwd -b /mosquitto/config/passwd pi01 YOUR_PI_PASSWORD
```

> **Windows PowerShell:** replace `${PWD}` with `${pwd}` (lowercase).

---

## Step 2 — Create .env

```bash
cp .env.example .env   # Linux / macOS
copy .env.example .env  # Windows
```

Edit `.env` and set:
- `POSTGRES_PASSWORD` — any secure password
- `SECRET_KEY` — run `python -c "import secrets; print(secrets.token_hex(32))"` to generate one
- `MQTT_PASSWORD` — the same password you used for the `server` user in Step 1
- Keep `MQTT_USERNAME=server` and `MQTT_DEVICE_ID=pi01`

---

## Step 3 — Build and start the stack

```bash
docker compose up -d --build
```

This builds the backend and frontend images, then starts all four containers. On subsequent runs after code changes, re-run with `--build` to rebuild affected images.

---

## Step 4 — View logs

```bash
docker compose logs -f           # all services
docker compose logs -f backend   # backend only
docker compose logs -f broker    # MQTT broker only
```

---

## Step 5 — Create the first admin account

```bash
docker compose exec backend python scripts/create_admin.py
```

---

## Step 6 — Run migrations manually (if needed)

Migrations run automatically on container startup. To run them manually:

```bash
docker compose exec backend alembic upgrade head
```

---

## Step 7 — Stop the stack

```bash
docker compose down          # stops containers, keeps data volumes
docker compose down -v       # stops containers AND deletes all data volumes
```

---

## Ports

| Service  | Host port | URL                        |
|----------|-----------|----------------------------|
| Frontend | 5173      | http://localhost:5173       |
| Backend  | 8000      | http://localhost:8000/docs  |
| Database | 5432      | localhost:5432              |
| Broker   | 1883      | localhost:1883              |

---

## Pi configuration

The Raspberry Pi connects to the broker over your LAN. In `pi/.env`, set:

```
BROKER_IP=<your machine's LAN IP>   # e.g. 192.168.1.10
MQTT_USERNAME=pi01
MQTT_PASSWORD=YOUR_PI_PASSWORD       # the password from Step 1
```

---

# Pointage Backend

FastAPI backend for the IoT facial recognition attendance system.

## Architecture

The Raspberry Pi identifies faces and publishes MQTT messages. This server:
- Subscribes to MQTT topics for identify events, enroll status, and gallery state
- Makes access decisions (authorized / forbidden / unknown) based on user status
- Persists passage logs and alerts in PostgreSQL
- Exposes a REST API for the React dashboard
- Uses JWT for admin authentication

## Setup

### 1. Create and activate virtual environment

```bash
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Linux / macOS
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
copy .env.example .env     # Windows
cp .env.example .env       # Linux / macOS
```

Edit `.env` with your PostgreSQL and MQTT credentials.

### 4. Create PostgreSQL database

```bash
createdb pointage_db
```

### 5. Run database migrations

```bash
alembic upgrade head
```

### 6. Create the first admin account

```bash
python scripts/create_admin.py
```

### 7. Start the development server

```bash
uvicorn app.main:app --reload
```

## API Documentation

Interactive docs available at http://localhost:8000/docs

## MQTT Topics

| Direction      | Topic                              | Description                     |
|----------------|------------------------------------|---------------------------------|
| Pi → Server    | `pointage/{device}/identify`       | Face identification result      |
| Pi → Server    | `pointage/{device}/enroll/status`  | Enrollment progress/completion  |
| Pi → Server    | `pointage/{device}/gallery/state`  | Current enrolled IDs on Pi      |
| Pi → Server    | `pointage/{device}/status`         | Device heartbeat / status       |
| Server → Pi    | `pointage/{device}/decision`       | Access decision response        |
| Server → Pi    | `pointage/{device}/enroll/cmd`     | Trigger face enrollment         |

## Decision Logic

| Condition                              | Decision     | Alert created |
|----------------------------------------|--------------|---------------|
| User found AND status = active         | authorized   | No            |
| User found AND status = suspended      | forbidden    | Yes           |
| User not found (unknown face)          | unknown      | Yes           |

## Project Structure

```
pointage-backend/
├── app/
│   ├── main.py              # FastAPI app, lifespan, middleware, routers
│   ├── core/
│   │   ├── config.py        # Pydantic settings (reads .env)
│   │   └── security.py      # JWT helpers, password hashing
│   ├── db/
│   │   ├── base.py          # SQLAlchemy DeclarativeBase
│   │   └── session.py       # Async engine + session factory
│   ├── models/              # SQLAlchemy ORM models
│   ├── schemas/             # Pydantic request/response schemas
│   ├── routers/             # FastAPI route handlers
│   └── mqtt/
│       ├── client.py        # paho-mqtt wrapper + publisher
│       └── handlers.py      # Incoming message processing
├── alembic/                 # Database migrations
├── scripts/
│   └── create_admin.py      # CLI to seed the first admin
├── alembic.ini
├── requirements.txt
├── .env.example
└── .env
```
