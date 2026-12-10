# FOODORA Full-Stack + AI RAG Starter

This project uses the supplied FOODORA frontend as its base and adds a FastAPI backend, SQL database models, CRUD endpoints, and a OpenAI-powered RAG chatbot.

## Project structure

- `frontend/` — supplied FOODORA HTML/CSS/JavaScript plus API config and chatbot.
- `backend/main.py` — FastAPI app, SQLite/PostgreSQL database, user/food/order/knowledge CRUD, and RAG chat endpoint.
- `backend/render.yaml` — Render Blueprint for web service + PostgreSQL database.
- `backend/.env.example` — environment variable template. Do not put real API keys in GitHub.

## Run backend locally (optional)

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs` to test the API. SQLite database is created automatically. Sample food and RAG knowledge are seeded at startup.

## Deploy backend to Render

1. Upload this project to a GitHub repository.
2. In Render, create a **Blueprint** and select the repository containing `backend/render.yaml`.
3. If Render asks for a root directory, use the repository root; the Blueprint build/start commands are configured for the backend folder? **Important:** easiest reliable setup is create a Web Service with Root Directory `backend`, Build Command `pip install -r requirements.txt`, Start Command `uvicorn main:app --host 0.0.0.0 --port $PORT`.
4. Add `OPENAI_API_KEY` in Render Environment. Create your own API key from the OpenAI platform. Keep it secret and never commit it to GitHub. Optionally set `OPENAI_MODEL` (default: `gpt-4o-mini`).
5. Add a PostgreSQL database on Render and set `DATABASE_URL` on the web service to its Internal Database URL. Render may provide a `postgres://` URL; the app normalizes it.
6. `CORS_ORIGINS` can remain `*` for the demo. For a public production app, set it to the exact frontend origin.
7. Deploy and test `https://YOUR-SERVICE.onrender.com/health` and `/docs`.

## Connect frontend to backend

1. Copy the deployed Render service URL.
2. Paste it into `frontend/config.js` as `window.FOODORA_API_BASE` (no trailing slash).
3. Deploy the `frontend` folder as the static website. Keep all six frontend files together.

## API endpoints

- `POST/GET/GET by id/PUT/DELETE /api/users`
- `POST/GET/GET by id/PUT/DELETE /api/foods`
- `POST/GET/GET by id/DELETE /api/orders`; `PATCH /api/orders/{id}/status`
- `GET/POST/DELETE /api/knowledge`
- `POST /api/chat` — retrieves matching Foodora knowledge (RAG) and, when `OPENAI_API_KEY` is set, sends the retrieved context to OpenAI.

## Important notes

- This is a learning/demo starter. The supplied frontend currently stores its cart, demo account and demo orders in browser `localStorage`. The backend CRUD endpoints and database are ready, but the original frontend account/cart/order screens have not yet been fully migrated to server-side persistence. The chatbot is connected to the backend when `config.js` has the correct URL.
- Login in the supplied frontend is a demo flow, not secure authentication. Do not use real passwords or personal payment details.
- Payments and delivery tracking are simulated. No real payment gateway or live rider tracking is connected.
- RAG retrieval currently uses lightweight keyword-overlap retrieval over the knowledge database, then grounds the OpenAI prompt in the retrieved passages. This avoids heavyweight embedding packages and works on a small Render instance; it is a basic RAG implementation, not vector-database semantic search.
