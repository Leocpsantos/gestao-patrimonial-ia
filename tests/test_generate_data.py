import sqlite3

from src.depreciation import USEFUL_LIFE_YEARS
from src.generate_data import generate_inventory, write_db


def test_generate_is_reproducible():
    a = generate_inventory(n=200, seed=7)
    b = generate_inventory(n=200, seed=7)
    assert a.equals(b)


def test_generate_shapes():
    df = generate_inventory()
    assert len(df) == 1500
    assert df["plaqueta"].is_unique
    assert df["plaqueta"].str.fullmatch(r"\d{6}").all()
    baixado = df["status"] == "Baixado"
    assert df.loc[baixado, "data_baixa"].notna().all()
    assert df.loc[~baixado, "data_baixa"].isna().all()
    assert (df.loc[baixado, "data_baixa"] >= df.loc[baixado, "data_aquisicao"]).all()
    assert df.loc[baixado, "motivo_baixa"].notna().all()
    assert set(df["categoria"]) <= set(USEFUL_LIFE_YEARS)
    assert (df["valor_aquisicao"] > 0).all()


def test_write_db_creates_tables(tmp_path):
    df = generate_inventory(n=50, seed=1)
    path = tmp_path / "inv.db"
    write_db(df, path)
    with sqlite3.connect(path) as con:
        tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        assert {"ativos", "setores", "categorias"} <= tables
        assert con.execute("select count(*) from ativos").fetchone()[0] == 50
