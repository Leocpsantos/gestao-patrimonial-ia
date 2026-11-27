import json
from datetime import date

import pandas as pd
import pytest

from src.analysis import build_metrics, save_json
from src.generate_data import write_db

REF = date(2026, 11, 27)


def _row(plaqueta, categoria, aquis, valor, estado="Bom", status="Ativo", baixa=None, motivo=None):
    return {
        "plaqueta": plaqueta, "descricao": "Item " + plaqueta, "categoria": categoria,
        "setor": "Financeiro", "unidade": "Matriz", "cidade": "Lucélia", "uf": "SP",
        "data_aquisicao": aquis, "valor_aquisicao": valor, "estado_conservacao": estado,
        "status": status, "data_baixa": baixa, "motivo_baixa": motivo,
    }


@pytest.fixture
def db(tmp_path):
    df = pd.DataFrame([
        _row("000001", "Informática", date(2024, 5, 27), 1200.0),            # 30 months -> 600
        _row("000002", "Informática", date(2015, 1, 1), 3000.0),             # fully depreciated, in use
        _row("000003", "Mobiliário", date(2026, 11, 27), 1000.0, "Ruim"),    # new, bad condition
        _row("000004", "Informática", date(2016, 1, 1), 5000.0, "Inservível",
             status="Baixado", baixa=date(2026, 3, 1), motivo="Obsolescência"),
        _row("000005", "Mobiliário", date(2020, 1, 1), 800.0, status="Em manutenção"),
    ])
    path = tmp_path / "inv.db"
    write_db(df, path)
    return path


def test_book_value_total_excludes_written_off(db):
    m = build_metrics(db, REF)
    # 600 + 0 + 1000 + (800 over 10y, 82 months -> 253.33)
    assert m["kpis"]["valor_contabil_total"] == pytest.approx(600 + 0 + 1000 + 253.33, abs=0.01)
    assert m["kpis"]["total_ativos"] == 5
    assert m["kpis"]["ativos_em_uso"] == 4
    assert m["kpis"]["baixas_ano_corrente"] == 1


def test_pct_depreciated_uses_assets_in_use(db):
    m = build_metrics(db, REF)
    k = m["kpis"]
    expected = 1 - k["valor_contabil_total"] / (1200 + 3000 + 1000 + 800)
    assert k["pct_depreciado"] == pytest.approx(expected, abs=0.001)


def test_critical_assets_never_include_written_off(db):
    m = build_metrics(db, REF)
    plaquetas = {c["plaqueta"] for c in m["criticos"]}
    assert plaquetas == {"000002", "000003"}
    assert m["criticos"][0]["plaqueta"] == "000002"  # sorted by acquisition value desc


def test_aggregates_present(db):
    m = build_metrics(db, REF)
    assert m["por_setor"][0]["setor"] == "Financeiro"
    assert {b["ano"] for b in m["baixas_por_ano"]} == {2026}
    assert m["baixas_por_ano"][0]["motivos"] == {"Obsolescência": 1}
    assert sum(c["qtd"] for c in m["conservacao"]) == 4


def test_save_json_keeps_accents(tmp_path):
    path = tmp_path / "out.json"
    save_json({"cidade": "Lucélia"}, path)
    text = path.read_text(encoding="utf-8")
    assert "Lucélia" in text
    assert json.loads(text)["cidade"] == "Lucélia"


def test_assets_after_reference_date_are_ignored(tmp_path):
    df = pd.DataFrame([
        _row("000001", "Informática", date(2024, 5, 27), 1200.0),
        _row("000002", "Informática", date(2027, 1, 10), 9999.0),  # bought after REF
    ])
    path = tmp_path / "inv.db"
    write_db(df, path)
    m = build_metrics(path, REF)
    assert m["kpis"]["total_ativos"] == 1
    assert m["kpis"]["valor_aquisicao_total"] == 1200.0


def test_total_critical_is_reported_even_when_list_is_capped(db, monkeypatch):
    import src.analysis as analysis
    monkeypatch.setattr(analysis, "MAX_CRITICAL", 1)
    m = analysis.build_metrics(db, REF)
    assert len(m["criticos"]) == 1
    assert m["kpis"]["total_criticos"] == 2
