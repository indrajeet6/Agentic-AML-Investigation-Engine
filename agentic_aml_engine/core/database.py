from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from typing import Any, Dict, List

try:
    import duckdb
except ImportError:  # pragma: no cover - optional dependency
    class _DuckDBFallback:
        def __init__(self, db_path: str):
            self._conn = sqlite3.connect(db_path)

        def execute(self, sql: str, params=()):
            return self._conn.execute(sql, params)

        def commit(self):
            self._conn.commit()

        def close(self):
            self._conn.close()

    class _DuckDBModule:
        DuckDBPyConnection = Any

        @staticmethod
        def connect(db_path: str):
            return _DuckDBFallback(db_path)

    duckdb = _DuckDBModule()

try:
    from agentic_aml_engine.core.models import Transaction
except ImportError:  # pragma: no cover
    from core.models import Transaction


def init_duckdb(db_path: str = "aml_mvp.duckdb") -> Any:
    """Initializes the local DuckDB instance and creates the required schema."""
    conn = duckdb.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            account_id VARCHAR PRIMARY KEY,
            customer_id VARCHAR,
            account_type VARCHAR,
            balance DOUBLE,
            device_fingerprint VARCHAR,
            ip_address VARCHAR,
            created_at TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS transactions (
            txn_id VARCHAR PRIMARY KEY,
            account_id VARCHAR,
            counterparty_id VARCHAR,
            amount DOUBLE,
            currency VARCHAR,
            timestamp TIMESTAMP,
            rail VARCHAR,
            direction VARCHAR,
            device_fingerprint VARCHAR,
            customer_id VARCHAR
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS alerts (
            alert_id VARCHAR PRIMARY KEY,
            subject_account_id VARCHAR,
            trigger_txn_id VARCHAR,
            rule_triggered VARCHAR,
            alert_timestamp TIMESTAMP
        )
        """
    )
    return conn


def seed_synthetic_population(conn: Any, account_count: int = 500) -> None:
    """Generates baseline customer and account records with normalized transaction history."""
    if conn is None:
        raise ValueError("A DuckDB connection is required")

    conn.execute("DELETE FROM accounts")
    conn.execute("DELETE FROM transactions")
    conn.execute("DELETE FROM alerts")

    now = datetime.utcnow()
    tx_counter = 1
    for i in range(1, account_count + 1):
        account_id = f"ACC-{i:03d}"
        customer_id = f"CUST-{i:03d}"
        device_fingerprint = f"DEV-{((i * 17) % 997) + 100:04d}"
        ip_address = f"10.12.{(i % 250) + 1}.{(i % 200) + 10}"
        balance = round(3500 + (i * 87.45) % 240000, 2)
        conn.execute(
            "INSERT INTO accounts (account_id, customer_id, account_type, balance, device_fingerprint, ip_address, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (account_id, customer_id, "CHECKING" if i % 2 else "BUSINESS", balance, device_fingerprint, ip_address, now - timedelta(days=(i % 330))),
        )

        for j in range(1, 8 + (i % 9)):
            txn_id = f"TXN-{tx_counter:06d}"
            tx_counter += 1
            counterparty = f"ACC-{((i + j) % account_count) + 1:03d}"
            amount = round(45 + (i * 13.7 + j * 9.1) % 11200, 2)
            direction = "INFLOW" if j % 2 == 0 else "OUTFLOW"
            if direction == "INFLOW":
                account_id_for_txn = counterparty
                counterparty_for_txn = account_id
            else:
                account_id_for_txn = account_id
                counterparty_for_txn = counterparty
            txn_ts = now - timedelta(days=(j * 5 + i) % 120, hours=(j * 2) % 12)
            conn.execute(
                "INSERT INTO transactions (txn_id, account_id, counterparty_id, amount, currency, timestamp, rail, direction, device_fingerprint, customer_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    txn_id,
                    account_id_for_txn,
                    counterparty_for_txn,
                    amount,
                    "USD",
                    txn_ts,
                    "WIRE" if amount > 10000 else "ACH",
                    direction,
                    device_fingerprint,
                    customer_id,
                ),
            )

    inject_typology_a_pass_through(conn)
    inject_typology_b_structuring(conn)
    inject_typology_c_circular_mule(conn)
    conn.commit()


def inject_typology_a_pass_through(conn: Any) -> None:
    """Injects ACC-101 rapid disbursement scenario into the database."""
    if conn is None:
        raise ValueError("A DuckDB connection is required")

    now = datetime.utcnow()
    base_txn_id = 900000
    conn.execute(
        "INSERT OR REPLACE INTO accounts (account_id, customer_id, account_type, balance, device_fingerprint, ip_address, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("ACC-101", "CUST-101", "BUSINESS", 95000.0, "DEV-1127", "10.11.3.18", now - timedelta(days=60)),
    )
    conn.execute(
        "INSERT OR REPLACE INTO accounts (account_id, customer_id, account_type, balance, device_fingerprint, ip_address, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("ACC-901", "CUST-901", "COMMERCIAL", 400000.0, "DEV-9921", "10.11.6.12", now - timedelta(days=180)),
    )
    for idx, amount in enumerate([95000.0, 42000.0, 23000.0, 19000.0, 11000.0], start=1):
        txn_id = f"TXN-{base_txn_id + idx:06d}"
        if idx == 1:
            account_id = "ACC-101"
            counterparty_id = "ACC-901"
            direction = "INFLOW"
        else:
            account_id = "ACC-101"
            counterparty_id = f"ACC-{201 + idx - 2:03d}"
            direction = "OUTFLOW"
        conn.execute(
            "INSERT OR REPLACE INTO transactions (txn_id, account_id, counterparty_id, amount, currency, timestamp, rail, direction, device_fingerprint, customer_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                txn_id,
                account_id,
                counterparty_id,
                amount,
                "USD",
                now - timedelta(minutes=90 - (idx * 9)),
                "WIRE" if amount > 10000 else "ACH",
                direction,
                "DEV-1127",
                "CUST-101",
            ),
        )
    conn.commit()


def inject_typology_b_structuring(conn: Any) -> None:
    """Injects ACC-102 structuring scenario with sub-threshold deposits."""
    if conn is None:
        raise ValueError("A DuckDB connection is required")

    now = datetime.utcnow()
    conn.execute(
        "INSERT OR REPLACE INTO accounts (account_id, customer_id, account_type, balance, device_fingerprint, ip_address, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("ACC-102", "CUST-102", "CHECKING", 95000.0, "DEV-4660", "10.22.3.38", now - timedelta(days=50)),
    )
    amounts = [9800.0, 9465.0, 9250.0, 9650.0, 9380.0]
    for idx, amount in enumerate(amounts, start=1):
        txn_id = f"TXN-{900100 + idx:06d}"
        conn.execute(
            "INSERT OR REPLACE INTO transactions (txn_id, account_id, counterparty_id, amount, currency, timestamp, rail, direction, device_fingerprint, customer_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                txn_id,
                "ACC-102",
                "ACC-902",
                amount,
                "USD",
                now - timedelta(hours=(idx * 6) + 1),
                "WIRE",
                "INFLOW",
                "DEV-4660",
                "CUST-102",
            ),
        )
    conn.commit()


def inject_typology_c_circular_mule(conn: Any) -> None:
    """Injects ACC-103 circular mule ring with shared device fingerprints."""
    if conn is None:
        raise ValueError("A DuckDB connection is required")

    now = datetime.utcnow()
    for account_id, customer_id in [("ACC-103", "CUST-103"), ("ACC-104", "CUST-104"), ("ACC-105", "CUST-105")]:
        conn.execute(
            "INSERT OR REPLACE INTO accounts (account_id, customer_id, account_type, balance, device_fingerprint, ip_address, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (account_id, customer_id, "BUSINESS", 25000.0, "DEV-FINGERPRINT-8821", "10.17.2.5", now - timedelta(days=70)),
        )

    flow = [
        ("TXN-900200", "ACC-103", "ACC-104", 18000.0, now - timedelta(hours=6)),
        ("TXN-900201", "ACC-104", "ACC-105", 18000.0, now - timedelta(hours=4)),
        ("TXN-900202", "ACC-105", "ACC-103", 18000.0, now - timedelta(hours=2)),
    ]
    for txn_id, account_id, counterparty_id, amount, ts in flow:
        conn.execute(
            "INSERT OR REPLACE INTO transactions (txn_id, account_id, counterparty_id, amount, currency, timestamp, rail, direction, device_fingerprint, customer_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                txn_id,
                account_id,
                counterparty_id,
                amount,
                "USD",
                ts,
                "WIRE",
                "INFLOW",
                "DEV-FINGERPRINT-8821",
                account_id.replace("ACC", "CUST"),
            ),
        )
    conn.commit()


def query_ledger_metrics(conn: Any, account_id: str) -> dict:
    """Reusable query helper for 90-day baselines, 7-day velocity, and sub-threshold counts."""
    if conn is None:
        raise ValueError("A DuckDB connection is required")

    ninety_days_ago = datetime.utcnow() - timedelta(days=90)
    seven_days_ago = datetime.utcnow() - timedelta(days=7)

    rows = conn.execute(
        "SELECT amount, direction, timestamp FROM transactions WHERE account_id = ? AND timestamp >= ? ORDER BY timestamp DESC",
        (account_id, ninety_days_ago.isoformat()),
    ).fetchall()
    if not rows:
        return {
            "rolling_90d_volume": 0.0,
            "rolling_90d_avg_amount": 0.0,
            "burst_velocity_ratio": 0.0,
            "outflow_to_inflow_ratio": 0.0,
            "sub_threshold_txns_count": 0,
        }

    def _as_dt(value: Any) -> datetime:
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        return datetime.utcnow()

    amounts = [float(row[0]) for row in rows]
    inflow = sum(float(row[0]) for row in rows if row[1] == "INFLOW")
    outflow = sum(float(row[0]) for row in rows if row[1] == "OUTFLOW")
    recent_rows = [row for row in rows if _as_dt(row[2]) >= seven_days_ago]
    recent_volume = sum(float(row[0]) for row in recent_rows)
    ninety_day_volume = sum(amounts)
    sub_threshold_count = sum(1 for value in amounts if 9000 <= value <= 9999)

    return {
        "rolling_90d_volume": round(ninety_day_volume, 2),
        "rolling_90d_avg_amount": round((ninety_day_volume / len(amounts)) if amounts else 0.0, 2),
        "burst_velocity_ratio": round((recent_volume / max(ninety_day_volume, 1.0)), 4),
        "outflow_to_inflow_ratio": round((outflow / max(inflow, 1.0)), 4),
        "sub_threshold_txns_count": sub_threshold_count,
    }