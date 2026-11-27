"""Asks Google Gemini for an executive summary of the inventory metrics.

Only aggregated numbers (and the top 10 critical assets) are sent, never the full
inventory. Without a GEMINI_API_KEY the step is skipped.
"""
import json
import os
import re
from datetime import datetime

from dotenv import load_dotenv

DEFAULT_MODEL = "gemini-3.5-flash-lite"
REQUIRED_KEYS = ("resumo_pt", "summary_en", "achados", "recomendacoes")

INSTRUCTIONS = """Você é um analista de controle patrimonial. Com base SOMENTE nos dados abaixo
(inventário fictício de uma empresa com matriz em Lucélia/SP), escreva um resumo executivo
para a diretoria. Não invente números: use apenas os que aparecem nos dados.

Responda apenas com um JSON neste formato:
{
  "resumo_pt": "um parágrafo de 3 a 4 frases em português",
  "summary_en": "the same paragraph in English",
  "achados": ["3 a 5 achados objetivos, em português, citando números dos dados"],
  "recomendacoes": ["3 recomendações práticas de gestão patrimonial, em português"]
}

DADOS:
"""


def build_prompt(metrics: dict) -> str:
    payload = {k: v for k, v in metrics.items() if k not in ("criticos", "generated_at")}
    payload["top_10_criticos"] = metrics.get("criticos", [])[:10]
    return INSTRUCTIONS + json.dumps(payload, ensure_ascii=False)


def parse_response(text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Gemini did not return valid JSON: {exc}") from exc
    if not isinstance(data, dict) or any(k not in data for k in REQUIRED_KEYS):
        raise ValueError("Gemini response is missing required keys")
    return {k: data[k] for k in REQUIRED_KEYS}


def summarize(metrics: dict, client=None) -> dict | None:
    load_dotenv()
    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    if client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return None
        from google import genai
        client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=model,
        contents=build_prompt(metrics),
        config={"response_mime_type": "application/json", "temperature": 0.3},
    )
    result = parse_response(response.text)
    result["model"] = model
    result["generated_at"] = datetime.now().isoformat(timespec="seconds")
    return result
