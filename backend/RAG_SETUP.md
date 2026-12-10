# FOODORA - Grok + RAG

Existing FOODORA frontend and CRUD backend are retained. The chatbot uses Grok (xAI) for answer generation and ChromaDB semantic retrieval for RAG.

## Added
- `backend/data/`: TXT and JSON knowledge files. Add verified FOODORA information here.
- `backend/rag/engine.py`: PDF/TXT/MD/JSON loading, chunking, FastEmbed embeddings, ChromaDB indexing and similarity retrieval.
- `POST /api/chat`: retrieves relevant chunks and sends context to Grok.
- `XAI_API_KEY` and `GROK_MODEL`: Grok configuration.

## Local setup (Windows PowerShell)
1. Extract the ZIP and open terminal in `foodora_fullstack\backend`.
2. Run:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env`. Add your xAI API key as `XAI_API_KEY`. Do not upload `.env` to GitHub.
4. In the same PowerShell terminal:
   ```powershell
   $env:XAI_API_KEY="your-real-xai-key"
   $env:GROK_MODEL="grok-3-mini"
   uvicorn main:app --reload
   ```
5. Open `http://127.0.0.1:8000/docs`. Test `POST /api/chat` using `{"message":"Which vegetarian food items are available?"}`.

## Add knowledge
Put `.txt`, `.md`, `.json` or text-based `.pdf` files inside `backend/data/`. The app reads those files and database knowledge, splits text into overlapping chunks, embeds them with FastEmbed, and stores vectors in ChromaDB. Chat requests retrieve the five most relevant chunks and provide them to Grok. Scanned/image-only PDFs need OCR first.

Included menu, restaurant and offer details are starter/demo data inherited from the supplied project, not verified live website data. Replace them with the current actual FOODORA information.

## Render
1. Push the extracted project to GitHub.
2. Create a Render Blueprint from `render.yaml`, or create a Python Web Service with Root Directory `backend`, Build Command `pip install -r requirements.txt`, Start Command `uvicorn main:app --host 0.0.0.0 --port $PORT`.
3. Add `XAI_API_KEY` in Render Environment. Set `GROK_MODEL` to a model available to your xAI account. Never commit the API key.
4. ChromaDB needs persistent disk storage if vectors must survive redeploys. Attach a Render persistent disk mounted at `/var/data` and keep `CHROMA_PATH=/var/data/chroma_db`. Otherwise the index can be rebuilt from knowledge files/database but may be lost when the instance is replaced.
5. Update `frontend/config.js` with the deployed backend URL and deploy the frontend as before.

## Notes
This changes the chatbot/RAG provider only; existing CRUD endpoints and frontend behavior are retained. Grok generates answers; ChromaDB + FastEmbed perform semantic retrieval. The xAI key is separate from an OpenAI key.
