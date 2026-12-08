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
