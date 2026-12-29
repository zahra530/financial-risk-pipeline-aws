"""Unit tests for the risk pipeline. Run: python3 -m unittest"""

from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

import pandas as pd

from src.transform import SchemaError, clean, curate, validate

SQL = Path("sql/default_rate_by_band.sql")


def frame(rows: int = 6) -> pd.DataFrame:
    data = {
        "ID": range(rows),
        "LIMIT_BAL": [40000, 60000, 120000, 200000, 350000, 50000][:rows],
        "AGE": [25, 34, 45, 51, 39, 29][:rows],
        "BILL_AMT1": [1000, -500, 20000, 90000, 300000, 0][:rows],
        "PAY_AMT1": [200, 0, 5000, 9000, 30000, 100][:rows],
        "default payment next month": [1, 0, 0, 1, 0, 1][:rows],
    }
    return pd.DataFrame(data)


class ValidateTests(unittest.TestCase):
    def test_accepts_a_good_frame(self):
        validate(frame())

    def test_rejects_missing_columns(self):
        with self.assertRaises(SchemaError):
            validate(frame().drop(columns=["BILL_AMT1"]))

    def test_rejects_a_non_binary_default_flag(self):
        bad = frame()
        bad.loc[0, "default payment next month"] = 2
        with self.assertRaises(SchemaError):
            validate(bad)

    def test_rejects_a_non_positive_limit(self):
        bad = frame()
        bad.loc[0, "LIMIT_BAL"] = 0
        with self.assertRaises(SchemaError):
            validate(bad)

    def test_allows_a_credit_balance(self):
        validate(frame())  # the second row has a negative bill amount


class CleanTests(unittest.TestCase):
    def test_renames_and_derives_fields(self):
        out = clean(frame())
        self.assertIn("defaulted", out.columns)
        self.assertNotIn("ID", out.columns)
        self.assertEqual(out.loc[0, "exposure"], 1000)
        self.assertEqual(out.loc[1, "exposure"], 0)          # floored at zero
        self.assertAlmostEqual(out.loc[2, "credit_utilisation"], 20000 / 120000)

    def test_curate_writes_a_file(self):
        target = curate(frame(), Path("/tmp/curated_test"))
        self.assertTrue(target.exists())
        self.assertEqual(len(pd.read_csv(target)), 6)


class QueryTests(unittest.TestCase):
    def test_query_groups_by_band(self):
        curated = clean(frame())
        connection = sqlite3.connect(":memory:")
        curated.to_sql("credit_default", connection, index=False)
        rows = list(connection.execute(SQL.read_text()))
        self.assertEqual(len(rows), 4)                        # four bands
        bands = {row[0]: row for row in rows}
        self.assertEqual(bands["under 50k"][2], 1)            # one client below 50k
        self.assertAlmostEqual(bands["under 50k"][1], 100.0)  # and it defaulted
        connection.close()


if __name__ == "__main__":
    unittest.main()
