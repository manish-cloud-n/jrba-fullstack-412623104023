# Aadukalam Sports Arena
Open this folder in VS Code. In PowerShell run:

    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe app.py

Open https://jrba-fullstack-412623104023.onrender.com Test account: arun@example.com / Arun@2026. For seed availability select Turf A and 2026-12-12. SQLite initializes automatically. Do not commit arena.db or .env.

| Setting | Default |
|---|---|
| APP_ENV | development |
| SECRET_KEY | dev-only-secret (replace in production) |
| DATABASE_PATH | arena.db |

Deployment: install requirements and start `gunicorn app:app`; set APP_ENV=production and a random SECRET_KEY. Free ephemeral hosting may reset the database. Live deployment, screenshots, AI log and authentic incremental Git history are not included.
