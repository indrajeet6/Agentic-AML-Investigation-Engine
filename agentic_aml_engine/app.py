from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path

# Ensure repository root is importable when launched via `streamlit run agentic_aml_engine/app.py`
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    import streamlit as st
except ImportError:  # pragma: no cover - optional dependency
    st = None

from agentic_aml_engine.agents.workflow import build_investigation_workflow
from agentic_aml_engine.core.config import Config
from agentic_aml_engine.core.database import init_duckdb, seed_synthetic_population
from agentic_aml_engine.core.models import AlertInput


SCENARIOS = {
    "ACC-101: Pass-Through": {
        "alert_id": "ALT-2026-101",
        "rule_triggered": "AML-HighVelocity-PassThrough",
        "subject_account_id": "ACC-101",
        "trigger_txn_id": "TXN-900001",
    },
    "ACC-102: Structuring": {
        "alert_id": "ALT-2026-102",
        "rule_triggered": "AML-SubThreshold-Structuring",
        "subject_account_id": "ACC-102",
        "trigger_txn_id": "TXN-900101",
    },
    "ACC-103: Circular Mule Ring": {
        "alert_id": "ALT-2026-103",
        "rule_triggered": "AML-Circular-MuleRing",
        "subject_account_id": "ACC-103",
        "trigger_txn_id": "TXN-900200",
    },
}


def ensure_database_seeded(db_path: str) -> None:
    """Initializes DuckDB and seeds the 500-account synthetic population if empty."""
    conn = init_duckdb(db_path)
    try:
        count = conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
        if count == 0:
            seed_synthetic_population(conn, account_count=500)
    finally:
        conn.close()


def run_investigation(alert_choice: str, db_path: str) -> tuple[dict, float]:
    """Executes the full LangGraph investigation workflow for the selected alert."""
    ensure_database_seeded(db_path)
    scenario = SCENARIOS[alert_choice]
    alert_input = AlertInput(
        alert_id=scenario["alert_id"],
        timestamp=datetime.utcnow(),
        rule_triggered=scenario["rule_triggered"],
        subject_account_id=scenario["subject_account_id"],
        trigger_txn_id=scenario["trigger_txn_id"],
    )

    workflow = build_investigation_workflow()
    start = time.perf_counter()
    final_state = workflow.invoke(
        {
            "alert_input": alert_input,
            "db_path": db_path,
            "grounding_checks_passed": False,
            "retry_count": 0,
        }
    )
    elapsed_ms = (time.perf_counter() - start) * 1000
    return final_state, elapsed_ms


def _to_dict(obj):
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        try:
            return obj.model_dump(mode="json")
        except TypeError:
            return obj.model_dump()
    return dict(obj.__dict__)


def render_sidebar(latency_ms: float | None = None, grounding_passed: bool | None = None):
    """Renders the alert selector, run button, and live execution metrics."""
    if st is None:
        return None, False

    st.sidebar.header("Alert Selection")
    alert_choice = st.sidebar.selectbox(
        "Investigation scenario",
        list(SCENARIOS.keys()),
    )
    run_clicked = st.sidebar.button("Run Autonomous Investigation", use_container_width=True)

    if latency_ms is not None:
        st.sidebar.metric("Pipeline Latency", f"{latency_ms:.0f} ms")
    if grounding_passed is not None:
        st.sidebar.metric("Grounding Gate", "PASSED" if grounding_passed else "FLAGGED")

    return alert_choice, run_clicked


def render_context_panel(alert_metadata, graph_data, ledger_metrics):
    """Renders alert metadata, DuckDB ledger metrics, and 2-hop NetworkX graph context."""
    if st is None:
        return

    st.subheader("Alert & Ledger Metrics")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("90d Volume", f"${ledger_metrics.get('rolling_90d_volume', 0):,.2f}")
    m2.metric("Burst Velocity", f"{ledger_metrics.get('burst_velocity_ratio', 0):.2f}")
    m3.metric("Outflow / Inflow", f"{ledger_metrics.get('outflow_to_inflow_ratio', 0):.2f}")
    m4.metric("Sub-Threshold Txns", int(ledger_metrics.get("sub_threshold_txns_count", 0)))

    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown("**Alert Metadata**")
        st.json(alert_metadata)
    with col_right:
        st.markdown("**2-Hop Graph Context (NetworkX)**")
        st.json(graph_data)


def render_evidence_ledger(transactions):
    """Renders the DuckDB transaction evidence table."""
    if st is None:
        return

    st.subheader("Deterministic Evidence Ledger (DuckDB)")
    if transactions:
        st.dataframe(transactions, use_container_width=True)
    else:
        st.caption("No transactions loaded")


def render_dossier_panel(dossier, alert_key: str):
    """Renders the compiled SAR narrative, grounding status, and disposition actions."""
    if st is None:
        return

    st.subheader("Audit-Ready Dossier")
    if dossier:
        if dossier.get("grounding_checks_passed"):
            st.success(
                f"Grounding Gate Passed | Typology: {dossier.get('primary_typology')} | "
                f"Confidence: {dossier.get('confidence_score', 0):.0%}"
            )
        else:
            st.warning("Grounding Gate flagged unsupported citations.")

        st.text_area(
            "SAR Narrative",
            value=dossier.get("sar_narrative", ""),
            height=220,
            key=f"sar_narrative_{alert_key}",
        )
        with st.expander("Full Investigation Dossier JSON", expanded=False):
            st.json(dossier)
    else:
        st.write("No dossier generated.")

    c1, c2, c3 = st.columns(3)
    if c1.button("Approve SAR & File", key=f"approve_{alert_key}", use_container_width=True):
        st.success(f"Disposition logged: SAR approved for {alert_key}.")
    if c2.button("Escalate to Senior L2", key=f"escalate_{alert_key}", use_container_width=True):
        st.info(f"Disposition logged: {alert_key} escalated to Senior L2.")
    if c3.button("Dismiss Alert as Benign", key=f"dismiss_{alert_key}", use_container_width=True):
        st.warning(f"Disposition logged: {alert_key} dismissed as benign.")


def main():
    """Main Streamlit application entry point integrating the UI components and LangGraph execution."""
    if st is None:
        return

    st.set_page_config(page_title="Agentic AML Investigation Engine", layout="wide")
    st.title("Agentic AML Investigation Engine")

    db_path = Config.DB_PATH
    prev_state = st.session_state.get("investigation_state")
    prev_latency = st.session_state.get("investigation_latency_ms")
    prev_grounding = prev_state.get("grounding_checks_passed") if isinstance(prev_state, dict) else None

    alert_choice, run_clicked = render_sidebar(prev_latency, prev_grounding)

    if (
        run_clicked
        or st.session_state.get("last_alert_choice") != alert_choice
        or "investigation_state" not in st.session_state
    ):
        with st.spinner(f"Running LangGraph investigation for {alert_choice}..."):
            final_state, elapsed_ms = run_investigation(alert_choice, db_path)
        st.session_state["last_alert_choice"] = alert_choice
        st.session_state["investigation_state"] = final_state
        st.session_state["investigation_latency_ms"] = elapsed_ms
        st.rerun()

    state = st.session_state["investigation_state"]
    alert_meta = _to_dict(state.get("alert_input"))
    ledger_metrics = _to_dict(state.get("ledger_metrics"))
    graph_context = _to_dict(state.get("graph_context"))
    transactions = state.get("hydrated_transactions") or []
    dossier = _to_dict(state.get("dossier"))

    render_context_panel(alert_meta, graph_context, ledger_metrics)
    render_evidence_ledger(transactions)
    render_dossier_panel(dossier, alert_choice)


if __name__ == "__main__":
    main()
