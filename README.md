# ALEX - AI Personal Life Control System

ALEX is a planned cross-platform personal life-control application. The target
architecture uses a Kivy frontend, FastAPI backend, local SQLite database, and a
cloud AI API integration. Windows packaging is planned with PyInstaller, and
Android packaging with Buildozer in WSL2 Ubuntu 24.04.

**Current status:** initial project scaffold and dependency setup only. No
application features, UI screens, API endpoints, database operations, AI calls,
or packaging builds are implemented yet.

## Architecture

The planned architecture is layered so that business logic can be shared across
Windows and Android:

- `alex/ui` - Kivy user interface (placeholder).
- `alex/backend` - FastAPI application and routes (placeholder).
- `alex/core` - shared domain models, services, and exceptions (placeholder).
- `alex/database` - SQLite connection and data models (placeholder).
- `alex/services` - application service layer (placeholder).
- `alex/integrations` - cloud AI client and other external integrations (placeholder).
- `alex/config` - typed application settings loaded from environment variables (placeholder).
- `assets` and `packaging` - reserved for future assets and platform packaging configuration.

The Kivy UI is intended to call shared core services directly on-device. The
FastAPI backend is planned to wrap the same core services for API access.

## Folder Structure

```text
D:\Alexa\
â”œâ”€â”€ main.py
â”œâ”€â”€ pyproject.toml
â”œâ”€â”€ README.md
â”œâ”€â”€ .gitignore
â”œâ”€â”€ .env.example
â”œâ”€â”€ requirements-lock.txt
â”œâ”€â”€ alex\
â”‚   â”œâ”€â”€ __init__.py
â”‚   â”œâ”€â”€ config\
â”‚   â”‚   â”œâ”€â”€ __init__.py
â”‚   â”‚   â””â”€â”€ settings.py
â”‚   â”œâ”€â”€ core\
â”‚   â”‚   â”œâ”€â”€ __init__.py
â”‚   â”‚   â””â”€â”€ exceptions.py
â”‚   â”œâ”€â”€ database\
â”‚   â”‚   â”œâ”€â”€ __init__.py
â”‚   â”‚   â”œâ”€â”€ connection.py
â”‚   â”‚   â””â”€â”€ models.py
â”‚   â”œâ”€â”€ backend\
â”‚   â”‚   â”œâ”€â”€ __init__.py
â”‚   â”‚   â”œâ”€â”€ app.py
â”‚   â”‚   â””â”€â”€ routes\
â”‚   â”‚       â””â”€â”€ __init__.py
â”‚   â”œâ”€â”€ ui\
â”‚   â”‚   â”œâ”€â”€ __init__.py
â”‚   â”‚   â”œâ”€â”€ app.py
â”‚   â”‚   â””â”€â”€ screens\
â”‚   â”‚       â””â”€â”€ __init__.py
â”‚   â”œâ”€â”€ services\
â”‚   â”‚   â””â”€â”€ __init__.py
â”‚   â””â”€â”€ integrations\
â”‚       â”œâ”€â”€ __init__.py
â”‚       â””â”€â”€ ai_client.py
â””â”€â”€ tests\
    â””â”€â”€ __init__.py
```

## Python Environment

The project uses the existing Python 3.12.10 (64-bit) virtual environment at
`D:\Alexa\venv`. Do not recreate the environment.

From PowerShell:

```powershell
cd D:\Alexa
.\venv\Scripts\Activate.ps1
python --version
```

From Command Prompt:

```bat
cd /d D:\Alexa
venv\Scripts\activate.bat
python --version
```

Verify the active interpreter and pip:

```powershell
python -c "import sys; print(sys.executable)"
python -m pip --version
```

## Dependency Installation

Runtime and development dependencies are declared in `pyproject.toml`. The
exact pinned package set installed in the current environment is recorded in
`requirements-lock.txt`.

To install the same pinned set into the activated virtual environment:

```powershell
python -m pip install -r requirements-lock.txt
```

SQLite support comes from Python's standard-library `sqlite3` module. SQLAlchemy
is intentionally not included at the scaffold stage; it can be added later if
the data layer requires an ORM or migration framework.

## Configuration

Application configuration will use environment variables. Start from the
template:

```powershell
Copy-Item .env.example .env
```

Then replace the placeholder values in `.env`. The `.env` file is ignored by
Git and must never contain values committed to the repository.

Template variables:

| Variable | Purpose |
|---|---|
| `AI_API_KEY` | Cloud AI provider API key placeholder |
| `AI_MODEL` | Cloud AI model name placeholder |
| `API_HOST` | FastAPI bind host placeholder |
| `API_PORT` | FastAPI bind port placeholder |
| `DATABASE_URL` | SQLite connection URL placeholder |
| `APP_ENV` | Application environment name placeholder |

The settings loader is not implemented yet; `.env.example` contains placeholders
only.

## Current Development Status

- Project scaffold and placeholder modules created.
- Python dependencies installed and verified in `D:\Alexa\venv`.
- No Kivy screens or UI behavior implemented.
- No FastAPI endpoints implemented.
- No SQLite schemas, queries, or database operations implemented.
- No cloud AI requests implemented.
- No reminders, voice input/output, authentication, notifications, or startup workflow implemented.
- No Windows EXE or Android APK has been generated.
# AI-Assitant
