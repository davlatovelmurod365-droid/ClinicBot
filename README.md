
# ClinicBot — Telegram Bot for Private Clinics

## About the Project

ClinicBot is a Telegram-based platform designed for private medical clinics.

The main goal of this project is to provide patients with convenient access to clinic information and medical services through a Telegram bot.

The project also includes a web-based administration panel for managing clinic information and services.

## Main Features

### Telegram Bot
- Clinic information
- Medical specialties
- Doctors and their experience
- Laboratory services and prices
- Diagnostic services and prices
- Medical treatments and procedures
- Surgical operations
- Patient management
- Access to laboratory test results
- Multi-clinic architecture

### Admin Panel
- Clinic management
- Doctor management (CRUD)
- Specialty management
- Patient management
- Administrator management
- Clinic settings
- Bot settings
- Role-based access control
- Authentication and session management

## Technology Stack

- Python
- aiogram 3
- PostgreSQL
- FastAPI
- Jinja2
- HTML
- CSS
- python-dotenv

## Project Architecture

The project is designed with a modular architecture.

Main components:

- Telegram Bot
- Web Administration Panel
- Database Layer
- Repository Layer
- Authentication and Authorization
- Clinic Management Modules

## Security

- Environment variables are used for sensitive configuration.
- `.env` is excluded from Git.
- `.env.example` is provided as a configuration template.
- Role-based access control is implemented.
- Administrator permissions are checked.
- Clinic data is separated.

## Installation

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### 2. Open the project directory

```bash
cd clinicBot
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the virtual environment

Windows:

```bash
.venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure environment variables

Copy `.env.example` to `.env` and enter your own configuration values.

### 7. Run the application

Create the tables in an empty database first: `psql -d your_database -f db/schema.sql`,
then apply the changes: `python migrate.py apply your_database`.
Without arguments `python migrate.py` only shows what is pending.

Admin panel (http://127.0.0.1:8000):

```bash
python -m uvicorn web_app:app
```

Telegram bots (connects every active clinic bot):

```bash
python main.py
```

### 8. Demo mode and test bot

Uses its own `clinicbot_demo` database with invented data. Clinic bots and
clinic data are not touched. For the bot, create a new bot in BotFather and put
its token in `.env` as `TEST_BOT_TOKEN`.

```bash
python demo.py bot
python demo.py panel
```

### 9. Backup

```bash
python backup.py
python backup.py restore backups/FILE.dump new_database_name
```

Restore always creates a new database. Keep `ENCRYPTION_KEY` in a separate safe
place: without it the bot tokens in a backup cannot be opened.

### 10. Logs

`logs/panel.log`, `logs/bot.log` and `logs/audit.log` (who changed what in the panel).

### 11. Run the tests

Tests use a separate database named `clinicbot_test`, never the real one.

```bash
pip install -r requirements-dev.txt
python -m pytest
```

### 12. Deployment

See [deploy/README.md](deploy/README.md).

## Project Status

The following modules have been implemented and tested:

- Admin Management
- Patients
- Operations
- Diagnostics
- Treatment
- Clinic Settings
- Authentication and Security

Further development and improvements are ongoing.

## Development

This project is being developed as an MVP for private medical clinics.

Future improvements may include:

- AI-powered medical assistant
- Doctor recommendations
- Online appointment booking
- Additional clinic integrations
- Production deployment

## License

All rights reserved.

This project is currently proprietary and is not licensed for public reuse.
