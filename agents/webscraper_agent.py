import requests
from bs4 import BeautifulSoup
from prompts.webscraper_prompts import WEBSCRAPER_SYSTEM_PROMPT
import os

GEMINI_API_KEY = os.environ.get("GOOGLE_API_KEY")  # Securely from env

SCRAPE_URLS = [
    "https://en.wikipedia.org/wiki/Numerical_control",
    "https://en.wikipedia.org/wiki/Six_Sigma",
    "https://en.wikipedia.org/wiki/Machine_tool",
]

# Helper function with retry
def safe_gemini_call(payload, headers, retries=2, timeout=20):
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    for attempt in range(retries):
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=timeout)
            data = response.json()
            cands = data.get("candidates", [])
            if cands and cands[0].get("content", {}).get("parts"):
                return cands[0]["content"]["parts"][0]["text"].strip()
            print(f"⚠ Gemini response empty on attempt {attempt + 1}")
        except Exception as e:
            print(f"❌ Gemini API error on attempt {attempt + 1}: {e}")
    return "⚠ No valid response from Gemini after retries."


def scrape_urls():
    all_text = ""
    for url in SCRAPE_URLS:
        try:
            resp = requests.get(url, timeout=10)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            text = " ".join(p.get_text(strip=True) for p in soup.find_all("p") if p.get_text(strip=True))
            all_text += f"\n\n=== {url} ===\n{text}"
        except Exception as e:
            print(f"❌ Failed scraping {url}: {e}")
    return all_text[:20000]  # Limit total length


def webscraper_generate_answer(query: str):
    scraped_content = scrape_urls()
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": GEMINI_API_KEY
    }

    if scraped_content.strip():
        # Case 1: scraped content available → guide Gemini with both
        prompt = f"""
{WEBSCRAPER_SYSTEM_PROMPT}

Scraped Content:
{scraped_content}

User Question:
{query}

Answer:
"""
    else:
        # Case 2: scraping failed/empty → fallback, just ask Gemini
        prompt = f"""
{WEBSCRAPER_SYSTEM_PROMPT}

User Question:
{query}

Answer (based only on your knowledge):
"""

    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt.strip()}]}],
        "generationConfig": {"temperature": 0, "maxOutputTokens": 512},  # Faster response
    }

    generated_text = safe_gemini_call(payload, headers, retries=2, timeout=20)

    return {
        "answer": generated_text,
        "sources": [{"url": u} for u in SCRAPE_URLS] if scraped_content.strip() else []
    }
