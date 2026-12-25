# CampusLost — College Lost & Found Portal

A clean, full-stack **Lost & Found Portal** for colleges built with **FastAPI**, **SQLite**, and responsive **HTML/CSS/JS**.

## Features
- Post **Lost** or **Found** items with category, location, date, description, contact info, and optional photo upload (JPG/PNG/WebP, max 2 MB)
- Real-time **dashboard counters** (`Total`, `Open Lost`, `Open Found`, `Claimed`)
- Instant **search & filters** by keyword, type, category, and status
- **4-digit PIN protection** (SHA-256 hashed in SQLite) to mark an item as **Claimed** or **Delete** it — no heavy login setup needed
- **Dark / Light theme** toggle saved in `localStorage`
- Auto-generated Swagger API docs at `/docs`

## Demo Data
4 sample college items are automatically added on first launch. The demo 4-digit PIN for those items is **`1234`**.

## Run Locally
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000` (API Docs at `http://127.0.0.1:8000/docs`).

## API Endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/stats` | Counts for dashboard cards |
| `GET` | `/api/items` | List/search/filter items (`type`, `category`, `status`, `q`) |
| `GET` | `/api/items/{id}` | Single item details |
| `POST` | `/api/items` | Create new item (with optional image upload) |
| `PATCH` | `/api/items/{id}/claim` | Mark item as claimed (requires 4-digit PIN) |
| `DELETE` | `/api/items/{id}?pin=1234` | Delete item (requires 4-digit PIN) |

## Deploy on Render (Free Tier)
1. Fork this repository to your GitHub account.
2. Go to [Render](https://render.com) → **New +** → **Web Service** → Connect your fork.
3. Choose **Docker** runtime and select the **Free** plan.
4. Click **Deploy Web Service**.
