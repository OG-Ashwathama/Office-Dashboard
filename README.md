# Office Dashboard

A modular Django office management application for employees, attendance, work reports, leave, shifts, payroll, documents, notifications, audit logs and backups.

## Quick start on Windows

Run `Office Dashboard Installer.exe` to install the app in your local user profile and create a Desktop shortcut. The installer requires Python 3.12+ and an internet connection for the first dependency setup. On a fresh install it prompts you to create the `Ashwathama` superior account; choose your own password. The Desktop shortcut opens the local app in your browser. You can also launch the project directly with `run_windows.bat`.

## Manual Windows setup

1. Install Python 3.12+, PostgreSQL and Git.
2. Open PowerShell in this folder.
3. Create and activate an environment:
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and set a unique `DJANGO_SECRET_KEY`.
5. Apply migrations:
   ```powershell
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```
6. Open `http://127.0.0.1:8000/login/`.

Development uses SQLite. Production uses PostgreSQL by selecting `config.settings.prod`; set PostgreSQL variables and run migrations.
The default office timezone is `Asia/Kolkata`; override it with `OFFICE_TIME_ZONE` if your office is elsewhere.

## User accounts

Only the active Django superuser named `Ashwathama` has superior access, including the Django admin site and account creation at `/users/`. The create-user shortcut below sign-in leads to this protected page; it does not enable public registration. Other accounts can be assigned ordinary application roles, but cannot be granted superior access through the account-creation form. New accounts are required to change their initial password on first sign-in. Every user can change their own password and upload a profile image from Edit profile, choose an animated cartoon avatar, or use the generated initials avatar. Concurrent sign-ins from multiple devices are allowed; use a shared HTTPS deployment for access from other devices, not Django's development server.

Ashwathama can open `/switch-account/`, re-enter the superior username and password, and select an active employee with a linked account. Use the banner to return to the superior account. Switch attempts are rate-limited and audited; employee passwords are never requested, and accounts requiring an initial password change are not eligible. Sign out from the sidebar to end the current session.

## Tests
```powershell
python manage.py test
```

## Backup and recovery
Use PostgreSQL `pg_dump` and `pg_restore` with encryption outside the application. Database and uploaded-media backups must be encrypted, verified and restored in a controlled process. The starting retention policy is 30 daily backups, 12 weekly backups and 12 monthly backups.

## Docker
Copy `.env.example` to `.env`, set the database password, then run:
```powershell
docker compose up --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```
