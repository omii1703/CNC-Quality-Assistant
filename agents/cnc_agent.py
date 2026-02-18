# agents/cnc_agent.py
import google.generativeai as genai
from sentence_transformers import SentenceTransformer
from db import get_db_connection
from prompts.cnc_prompts import CNC_SYSTEM_PROMPT, CNC_MANUAL_SUMMARY

embed_model = SentenceTransformer("all-MiniLM-L6-v2")

def cnc_search_similar(query: str, top_k: int = 3):
    conn = get_db_connection()
    cur = conn.cursor()
    query_embedding = embed_model.encode(query).tolist()
    cur.execute("""
        SELECT id, pdf_name, chunk_text
        FROM pdf_embeddings
        ORDER BY embedding <-> %s::vector
        LIMIT %s;
    """, (str(query_embedding), top_k))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def cnc_generate_answer(query: str, top_k: int = 3):
    retrieved = cnc_search_similar(query, top_k)
    if not retrieved:
        return {"answer": "I don’t have enough information in my CNC database.", "sources": []}

    chunks = [r[2] for r in retrieved]
    context = "\n".join(chunks)

    prompt = f"""
{CNC_SYSTEM_PROMPT}

Manual Summary:
{CNC_MANUAL_SUMMARY}

Relevant Extracts:
{context}

User Question:
{query}

Answer:
"""
    model = genai.GenerativeModel("gemini-2.0-flash")
    resp = model.generate_content(prompt, generation_config={"temperature": 0, "max_output_tokens": 800})
    return {"answer": (resp.text or "").strip(), "sources": [{"id": r[0], "pdf": r[1]} for r in retrieved]}
