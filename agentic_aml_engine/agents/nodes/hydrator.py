from __future__ import annotations

from typing import Any

try:
    from agentic_aml_engine.agents.state import AgentState
    from agentic_aml_engine.core.database import init_duckdb, query_ledger_metrics
    from agentic_aml_engine.core.models import AlertInput, GraphContext, LedgerMetrics
    from agentic_aml_engine.graph.entity_graph import build_entity_graph, extract_2_hop_context
except ImportError:  # pragma: no cover
    from agents.state import AgentState
    from core.database import init_duckdb, query_ledger_metrics
    from core.models import AlertInput, GraphContext, LedgerMetrics
    from graph.entity_graph import build_entity_graph, extract_2_hop_context


def hydrator_node(state: AgentState) -> AgentState:
    """
    Ingests AlertInput, fetches 90-day ledger metrics from DuckDB,
    and extracts 2-hop graph context from the entity graph.
    """
    alert_input = state.get("alert_input")
    if isinstance(alert_input, dict):
        alert_input = AlertInput(**alert_input)
    if alert_input is None:
        return state

    subject_account_id = alert_input.subject_account_id
    db_path = state.get("db_path") or "aml_mvp.duckdb"
    state["db_path"] = db_path
    conn = init_duckdb(db_path)
    try:
        metrics = query_ledger_metrics(conn, subject_account_id)
        graph = build_entity_graph(conn)
        graph_context = extract_2_hop_context(graph, subject_account_id)
        related_txns = conn.execute(
            "SELECT txn_id, account_id, counterparty_id, amount, direction, timestamp FROM transactions WHERE account_id = ? OR counterparty_id = ? ORDER BY timestamp DESC LIMIT 25",
            (subject_account_id, subject_account_id),
        ).fetchall()
    finally:
        conn.close()

    state["ledger_metrics"] = LedgerMetrics(
        rolling_90d_volume=float(metrics.get("rolling_90d_volume", 0.0)),
        rolling_90d_avg_amount=float(metrics.get("rolling_90d_avg_amount", 0.0)),
        burst_velocity_ratio=float(metrics.get("burst_velocity_ratio", 0.0)),
        outflow_to_inflow_ratio=float(metrics.get("outflow_to_inflow_ratio", 0.0)),
        sub_threshold_txns_count=int(metrics.get("sub_threshold_txns_count", 0)),
    )
    state["graph_context"] = GraphContext(
        connected_entities=graph_context.get("connected_entities", []),
        shared_identifiers=graph_context.get("shared_identifiers", []),
        circular_loops_detected=bool(graph_context.get("circular_loops_detected", False)),
    )
    state["hydrated_transactions"] = [
        {
            "txn_id": row[0],
            "account_id": row[1],
            "counterparty_id": row[2],
            "amount": row[3],
            "direction": row[4],
            "timestamp": str(row[5]),
        }
        for row in related_txns
    ]
    return state