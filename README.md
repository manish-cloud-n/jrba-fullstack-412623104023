# Aadukalam Sports Arena
Open this folder in VS Code. In PowerShell run:

    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe app.py

Open https://jrba-fullstack-412623104023-2.onrender.com/ Test account: arun@example.com / Arun@2026. For seed availability select Turf A and 2026-12-12. SQLite initializes automatically. Do not commit arena.db or .env.

| Setting | Default |
|---|---|
| APP_ENV | development |
| SECRET_KEY | dev-only-secret (replace in production) |
| DATABASE_PATH | arena.db |

## Deploy on Render

The existing service at https://jrba-fullstack-412623104023-2.onrender.com/ is connected to this repository's `main` branch and automatically deploys pushes. The included `render.yaml` defines a free Python service for a new Blueprint deployment; applying it creates a separate service named `aadukalam-sports-arena`.

For the existing service, set `APP_ENV` to `production` and generate `SECRET_KEY` in Render, then save and redeploy. Keep `DATABASE_PATH` as `arena.db`. The `/api/health` endpoint is used for health checks.

This free configuration stores SQLite data in `arena.db`, which is ephemeral: bookings can be lost when the service restarts or redeploys. Use a paid Render persistent disk and set `DATABASE_PATH` to a file under its mount path if bookings must persist. Live deployment, screenshots, AI log and authentic incremental Git history are not included.
