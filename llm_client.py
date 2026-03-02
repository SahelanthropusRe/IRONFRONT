import requests
import json

OLLAMA_URL = "http://localhost:11434/api/generate"

def query_llm(prompt: str, model="mistral"):
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False
    }

    r = requests.post(OLLAMA_URL, json=payload, timeout=30)
    r.raise_for_status()
    data = r.json()

    return data.get("response", "").strip()
