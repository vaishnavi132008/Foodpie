# FOODORA Grok + PDF RAG

## Knowledge PDF
Place `FOODORA_KNOWLEDGE_BASE.pdf` in `backend/data/`. The RAG engine reads text-based PDF files from this folder using `pypdf`. The PDF contains FOODORA navigation, sample menu, restaurants, sample offers, demo cart/checkout/order tracking details, limitations and the assistant's answer policy.

## Scope restriction
`POST /api/chat` now blocks unrelated questions before calling Grok. It allows FOODORA-related topics, retrieves relevant chunks from the PDF and other FOODORA data files, and refuses when retrieval does not find sufficiently relevant context. The Grok system prompt also repeats the FOODORA-only restriction. This is an application-level guard, not a perfect guarantee against every possible phrasing; review logs and expand the topic terms if legitimate FOODORA questions are blocked.

## Important
Menu, restaurant, price, promotion and delivery details in the PDF are marked as starter/demo data. Replace them with verified live FOODORA information before using this as a real customer support bot. Do not put `XAI_API_KEY` in GitHub; set it in Render Environment.

## Deploy
Keep the existing Render service. Commit the changed `backend/main.py`, `backend/rag/engine.py`, `backend/requirements.txt`, `backend/RAG_SETUP.md`, and the new `backend/data/FOODORA_KNOWLEDGE_BASE.pdf` file. Render should redeploy from the existing GitHub connection.
