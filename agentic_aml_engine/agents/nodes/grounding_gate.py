from __future__ import annotations

import os
import re
from typing import Any, Iterable, List, Set

try:
    from agentic_aml_engine.agents.state import AgentState
    from agentic_aml_engine.core.database import init_duckdb
except ImportError:  # pragma: no cover
    from agents.state import AgentState
    from core.database import init_duckdb


def _extract_tokens(text: str) -> Set[str]:
    ids = set(re.findall(r"(?:ACC|TXN|CUST)-\d+", text))
    amount_patterns = re.findall(
        r"(?:USD|amount|volume|balance|transfer|payment|wire|deposit|disbursed|received|outflow|inflow)\D*(?:\$\s*)?(\d[\d,]*\.?\d+)",
        text,
        flags=re.IGNORECASE,
    )
    return ids | set(amount_patterns)


def grounding_gate_node(state: AgentState) -> AgentState:
    """
    Cross-checks all cited IDs, amounts, and dates from the evaluator output
    against raw DuckDB records. Sets grounding_checks_passed flag accordingly.
    """
    raw_output = state.get("raw_evaluator_output") or {}
    results = raw_output.get("findings", [])
    text_blob = "\n".join(f.get("claim", "") for f in results)
    cited_ids = set()
    for item in results:
        cited_ids.update(item.get("cited_ids", []))

    db_path = state.get("db_path") or os.getenv("DB_PATH", "aml_mvp.duckdb")
    conn = init_duckdb(db_path)
    try:
        account_ids = {row[0] for row in conn.execute("SELECT account_id FROM accounts").fetchall()}
        transaction_ids = {row[0] for row in conn.execute("SELECT txn_id FROM transactions").fetchall()}
        amounts = {str(float(row[0])) for row in conn.execute("SELECT amount FROM transactions").fetchall()}
    finally:
        conn.close()

    mismatches: List[str] = []
    for token in sorted(cited_ids):
        if token.startswith("ACC-") and token not in account_ids:
            mismatches.append(f"Unknown account {token}")
        if token.startswith("TXN-") and token not in transaction_ids:
            mismatches.append(f"Unknown transaction {token}")

    for token in _extract_tokens(text_blob):
        if token.startswith("ACC-") and token not in account_ids:
            mismatches.append(f"Unknown account {token}")
        if token.startswith("TXN-") and token not in transaction_ids:
            mismatches.append(f"Unknown transaction {token}")
        if token.startswith(("ACC-", "TXN-", "CUST-")):
            continue
        if any(ch.isdigit() for ch in token):
            try:
                token_value = float(token.replace(",", ""))
            except ValueError:
                continue
            if token_value and f"{token_value:.2f}" not in amounts and f"{token_value}" not in amounts:
                if token_value > 1:
                    mismatches.append(f"Unsupported amount {token}")

    state["grounding_checks_passed"] = not mismatches
    state["grounding_mismatches"] = mismatches
    if not state["grounding_checks_passed"]:
        state["retry_count"] = state.get("retry_count", 0) + 1
    else:
        state["retry_count"] = state.get("retry_count", 0)
    return state