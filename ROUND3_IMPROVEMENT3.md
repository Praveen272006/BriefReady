# Round 3 – Improvement 3: Interactive Project Scope and Change Management

This update adds persistent project history and scope versioning to BriefReady.

## Features
- Save an analysed project as a Version 1 baseline.
- Edit the project brief and save subsequent versions with a change note.
- Browse saved projects and reopen their latest saved version.
- Review version history, restore an earlier version into the editor, and save that restored content as a new version.
- Compare a historical brief with the latest version; added and removed lines are highlighted.
- Track approval state: Draft, Pending approval, or Approved.
- Preserve the analysis result and deliverables checklist in each version snapshot.

## Backend storage
- SQLite database; no external database service is required for local development.
- Default database: `backend/data/briefready.db`.
- Override with `DATABASE_PATH` (absolute path recommended in deployment).
- The database is created automatically when the API starts.

## API endpoints
- `POST /api/projects` – create a project and its Version 1 baseline.
- `GET /api/projects` – list saved projects.
- `GET /api/projects/{project_id}` – retrieve a project and all versions.
- `POST /api/projects/{project_id}/versions` – save a new version.
- `PATCH /api/projects/{project_id}/approval` – update approval status.

## Local setup
Backend (from `backend`):
```powershell
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
Frontend (from `frontend`):
```powershell
npm ci
npm run dev
```

## Deployment note
Render's default filesystem may be ephemeral. To retain SQLite project history across restarts and deployments, attach a Render persistent disk and set `DATABASE_PATH` to a file on its mount path (for example `/var/data/briefready.db`). Without a persistent disk, use a managed database before relying on the deployed app for long-term history. Keep the database file out of Git and ZIP submissions.
