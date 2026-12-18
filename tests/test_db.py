import sqlite3
from datetime import datetime
from unittest.mock import Mock, patch

import pytest

from db import get_saved_rate, init_db, save_rate


@pytest.fixture
def temp_db(tmp_path):
    db_path = tmp_path / "test_currency.db"
    with patch("db.DB_NAME", str(db_path)):
        init_db()
        yield db_path


def test_init_db_creates_table(temp_db):
    with sqlite3.connect(temp_db) as conn:
        columns = conn.execute("PRAGMA table_info(rates)").fetchall()
    assert [column[1] for column in columns] == ["id", "currency", "rate", "fetched_at"]


def test_save_rate_new_record(temp_db):
    save_rate(1, "USD", 90.5)
    with sqlite3.connect(temp_db) as conn:
        row = conn.execute("SELECT id, currency, rate FROM rates").fetchone()
    assert row == (1, "USD", 90.5)


def test_save_rate_update_existing(temp_db):
    save_rate(1, "USD", 90.0)
    save_rate(1, "USD", 95.0)
    with sqlite3.connect(temp_db) as conn:
        rows = conn.execute("SELECT id, currency, rate FROM rates").fetchall()
    assert rows == [(1, "USD", 95.0)]


def test_save_rate_date_format(temp_db):
    before = datetime.now().replace(microsecond=0)
    save_rate(1, "USD", 90.0)
    after = datetime.now().replace(microsecond=0)
    with sqlite3.connect(temp_db) as conn:
        date_str = conn.execute("SELECT fetched_at FROM rates").fetchone()[0]
    saved_date = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    assert before <= saved_date <= after
    assert saved_date.strftime("%Y-%m-%d %H:%M:%S") == date_str


def test_save_rate_multiple_currencies(temp_db):
    save_rate(1, "USD", 90.0)
    save_rate(2, "EUR", 100.0)
    save_rate(3, "RUB", 1.0)
    with sqlite3.connect(temp_db) as conn:
        rows = conn.execute("SELECT currency, rate FROM rates ORDER BY id").fetchall()
    assert rows == [("USD", 90.0), ("EUR", 100.0), ("RUB", 1.0)]


def test_save_rate_edge_cases(temp_db):
    for currency_id, rate in enumerate([0.0, 0.00001, 1000000.0], start=1):
        save_rate(currency_id, f"TEST{currency_id}", rate)
        assert get_saved_rate(f"TEST{currency_id}") == pytest.approx(rate)


def test_save_rate_database_connection_error(temp_db):
    with patch("db.sqlite3.connect", side_effect=sqlite3.OperationalError("DB error")):
        with pytest.raises(sqlite3.OperationalError):
            save_rate(1, "USD", 90.0)


def test_save_rate_commit_error(temp_db):
    connection = Mock()
    connection.commit.side_effect = sqlite3.OperationalError("Commit error")
    with patch("db.sqlite3.connect", return_value=connection):
        with pytest.raises(sqlite3.OperationalError):
            save_rate(1, "USD", 90.0)
    connection.commit.assert_called_once()


def test_save_rate_parameter_types(temp_db):
    save_rate("1", "USD", "90.5")
    with sqlite3.connect(temp_db) as conn:
        row = conn.execute("SELECT id, currency, rate FROM rates").fetchone()
    assert row == (1, "USD", 90.5)
    with pytest.raises(sqlite3.IntegrityError):
        save_rate("invalid", "EUR", 100.0)


def test_save_rate_sql_injection_protection(temp_db):
    suspicious_currency = "USD'); DROP TABLE rates; --"
    save_rate(1, suspicious_currency, 90.0)
    assert get_saved_rate(suspicious_currency) == 90.0
    save_rate(2, "EUR", 100.0)
    assert get_saved_rate("EUR") == 100.0


def test_get_saved_rate_success(temp_db):
    save_rate(1, "USD", 90.5)
    assert get_saved_rate("USD") == 90.5


def test_get_saved_rate_default_currency(temp_db):
    save_rate(1, "USD", 90.0)
    save_rate(2, "EUR", 100.0)
    assert get_saved_rate("USD") == 90.0


def test_get_saved_rate_nonexistent_currency(temp_db):
    save_rate(1, "USD", 90.0)
    assert get_saved_rate("GBP") is None


def test_get_saved_rate_empty_database(temp_db):
    assert get_saved_rate("USD") is None


def test_get_saved_rate_multiple_currencies(temp_db):
    rates = {"USD": 90.0, "EUR": 100.0, "RUB": 1.0}
    for currency_id, (currency, rate) in enumerate(rates.items(), start=1):
        save_rate(currency_id, currency, rate)
    for currency, rate in rates.items():
        assert get_saved_rate(currency) == rate


def test_get_saved_rate_case_sensitivity(temp_db):
    save_rate(1, "USD", 90.0)
    assert get_saved_rate("USD") == 90.0
    assert get_saved_rate("usd") is None


def test_get_saved_rate_sql_injection_protection(temp_db):
    save_rate(1, "USD", 90.0)
    assert get_saved_rate("USD' OR '1'='1") is None
    assert get_saved_rate("USD") == 90.0


def test_get_saved_rate_database_connection_error(temp_db):
    with patch("db.sqlite3.connect", side_effect=sqlite3.OperationalError("DB error")):
        with pytest.raises(sqlite3.OperationalError):
            get_saved_rate("USD")
