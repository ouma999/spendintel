import duckdb
import pandas as pd

from app import etl, quality

SAMPLE = "data/sample_spend.csv"


def test_transform_drops_bad_rows_and_duplicates():
    raw = etl.extract(SAMPLE)
    clean = etl.transform(raw)
    assert len(clean) < len(raw)
    assert (clean["amount"] > 0).all()
    assert clean["transaction_date"].notna().all()
    assert not clean.duplicated().any()


def test_vendor_names_are_standardized():
    clean = etl.transform(etl.extract(SAMPLE))
    assert "Aws" not in set(clean["vendor"]) or clean["vendor"].str.strip().eq(clean["vendor"]).all()


def test_quality_score_penalizes_dirty_data():
    good = pd.DataFrame({
        "transaction_date": ["2026-01-01", "2026-01-02"],
        "vendor": ["A", "B"], "category": ["X", "Y"], "amount": [10.0, 20.0],
    })
    bad = pd.DataFrame({
        "transaction_date": ["oops", None],
        "vendor": ["A", None], "category": ["X", "Y"], "amount": [-1, None],
    })
    assert quality.score(good)["score"] == 100.0
    assert quality.score(bad)["score"] < 50


def test_pipeline_loads_and_records_lineage():
    con = duckdb.connect(":memory:")
    result = etl.run_pipeline(con, SAMPLE, source_name="sample")
    assert result["run_id"] == 1
    assert result["rows_loaded"] > 0
    loaded = con.execute(f"SELECT COUNT(*) FROM {etl.TABLE}").fetchall()[0][0]
    assert loaded == result["rows_loaded"]
    run = con.execute(f"SELECT source, rows_loaded FROM {etl.RUNS}").fetchall()[0]
    assert run == ("sample", result["rows_loaded"])
