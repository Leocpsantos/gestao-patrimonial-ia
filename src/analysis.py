"""Turns the SQLite inventory into the metrics the dashboard shows.

SQL does the filtering and grouping; pandas computes depreciation per asset
(book value depends on the reference date, so it is not stored in the database).
"""
import json
import sqlite3
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from src.depreciation import book_value

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
BAD_CONDITION = {"Ruim", "Inservível"}
MAX_CRITICAL = 200


def _query(con: sqlite3.Connection, name: str, ref: date) -> pd.DataFrame:
    sql = (SQL_DIR / name).read_text(encoding="utf-8")
    return pd.read_sql(sql, con, params={"ref": ref.isoformat()})


def _group(df: pd.DataFrame, key: str) -> list[dict]:
    g = (df.groupby(key)
           .agg(qtd=("plaqueta", "count"),
                valor_aquisicao=("valor_aquisicao", "sum"),
                valor_contabil=("valor_contabil", "sum"))
           .round(2)
           .sort_values("valor_contabil", ascending=False)
           .reset_index())
    return g.to_dict(orient="records")


def build_metrics(db_path: Path, ref: date) -> dict:
    with sqlite3.connect(db_path) as con:
        in_use = _query(con, "01_ativos_em_uso.sql", ref)
        write_offs = _query(con, "02_baixas_por_ano.sql", ref)
        condition = _query(con, "03_conservacao.sql", ref)
        status = _query(con, "04_resumo_status.sql", ref)

    in_use["data_aquisicao"] = pd.to_datetime(in_use["data_aquisicao"]).dt.date
    in_use["valor_contabil"] = [
        book_value(c, d, life, ref)
        for c, d, life in zip(in_use["valor_aquisicao"], in_use["data_aquisicao"], in_use["vida_util_anos"])
    ]
    in_use["idade_anos"] = [round((ref - d).days / 365.25, 1) for d in in_use["data_aquisicao"]]

    cost_total = float(in_use["valor_aquisicao"].sum())
    book_total = round(float(in_use["valor_contabil"].sum()), 2)

    critical = in_use[(in_use["valor_contabil"] == 0) | in_use["estado_conservacao"].isin(BAD_CONDITION)].copy()
    critical["motivo"] = [
        "Totalmente depreciado" + (" e em mau estado" if e in BAD_CONDITION else "") if v == 0 else "Mau estado de conservação"
        for v, e in zip(critical["valor_contabil"], critical["estado_conservacao"])
    ]
    total_critical = len(critical)
    critical = critical.sort_values("valor_aquisicao", ascending=False).head(MAX_CRITICAL)

    per_year = []
    for year, grp in write_offs.groupby("ano"):
        per_year.append({
            "ano": int(year),
            "qtd": int(grp["qtd"].sum()),
            "valor_aquisicao": round(float(grp["valor_aquisicao"].sum()), 2),
            "motivos": {m: int(q) for m, q in zip(grp["motivo"], grp["qtd"])},
        })

    status_counts = dict(zip(status["status"], status["qtd"].astype(int)))
    current_year = next((y["qtd"] for y in per_year if y["ano"] == ref.year), 0)

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "ref_date": ref.isoformat(),
        "kpis": {
            "total_ativos": int(sum(status_counts.values())),
            "ativos_em_uso": int(len(in_use)),
            "em_manutencao": int(status_counts.get("Em manutenção", 0)),
            "valor_aquisicao_total": round(cost_total, 2),
            "valor_contabil_total": book_total,
            "pct_depreciado": round(1 - book_total / cost_total, 4) if cost_total else 0.0,
            "totalmente_depreciados_em_uso": int((in_use["valor_contabil"] == 0).sum()),
            "baixas_ano_corrente": int(current_year),
            "total_criticos": int(total_critical),
        },
        "por_setor": _group(in_use, "setor"),
        "por_categoria": _group(in_use, "categoria"),
        "por_uf": _group(in_use, "uf"),
        "baixas_por_ano": per_year,
        "conservacao": [{"estado": e, "qtd": int(q)} for e, q in zip(condition["estado"], condition["qtd"])],
        "criticos": [
            {
                "plaqueta": r.plaqueta, "descricao": r.descricao, "setor": r.setor,
                "categoria": r.categoria, "unidade": r.unidade, "idade_anos": r.idade_anos,
                "valor_aquisicao": r.valor_aquisicao, "valor_contabil": r.valor_contabil,
                "estado_conservacao": r.estado_conservacao, "motivo": r.motivo,
            }
            for r in critical.itertuples()
        ],
    }


def save_json(obj: dict, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
