import pytest

from src import ai_summary
from src.ai_summary import build_prompt, parse_response, summarize

GOOD = '{"resumo_pt": "Resumo", "summary_en": "Summary", "achados": ["a"], "recomendacoes": ["r"]}'


def _metrics():
    return {
        "ref_date": "2026-11-27",
        "kpis": {"total_ativos": 1500, "valor_contabil_total": 10.0},
        "por_setor": [], "por_categoria": [], "por_uf": [], "baixas_por_ano": [], "conservacao": [],
        "criticos": [{"plaqueta": f"{i:06d}", "descricao": "x", "valor_aquisicao": 1} for i in range(50)],
    }


def test_parse_response_plain_json():
    assert parse_response(GOOD)["resumo_pt"] == "Resumo"


def test_parse_response_strips_code_fences():
    assert parse_response("```json\n" + GOOD + "\n```")["summary_en"] == "Summary"


def test_parse_response_rejects_prose():
    with pytest.raises(ValueError):
        parse_response("Aqui está o resumo: tudo certo.")


def test_parse_response_rejects_missing_keys():
    with pytest.raises(ValueError):
        parse_response('{"resumo_pt": "x"}')


def test_prompt_has_kpis_and_at_most_ten_assets():
    prompt = build_prompt(_metrics())
    assert "1500" in prompt
    assert prompt.count('"plaqueta"') <= 10


class FakeModels:
    def __init__(self, text):
        self.text = text

    def generate_content(self, **kwargs):
        return type("R", (), {"text": self.text})()


class FakeClient:
    def __init__(self, text):
        self.models = FakeModels(text)


def test_summarize_with_fake_client():
    result = summarize(_metrics(), client=FakeClient(GOOD))
    assert result["achados"] == ["a"]
    assert result["model"]


def test_summarize_without_key_returns_none(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(ai_summary, "load_dotenv", lambda *a, **k: None)
    assert summarize(_metrics()) is None
