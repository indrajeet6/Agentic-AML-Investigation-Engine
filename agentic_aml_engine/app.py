try:
    import streamlit as st
except ImportError:  # pragma: no cover - optional dependency
    st = None


def render_sidebar():
    """Renders the alert selector, run button, and metrics panel."""
    if st is None:
        return

    st.sidebar.header("Alert Selection")
    alert_choice = st.sidebar.selectbox(
        "Investigation scenario",
        ["ACC-101: Pass-Through", "ACC-102: Structuring", "ACC-103: Circular Mule Ring"],
    )
    st.sidebar.button("Run Autonomous Investigation")
    st.sidebar.metric("Latency", "1.8s")
    st.sidebar.metric("Tokens", "1,240")
    return alert_choice


def render_context_panel(alert_metadata, graph_data):
    """Renders the left-side alert metadata and pyvis network graph visualization."""
    if st is None:
        return

    st.subheader("Alert & Graph Context")
    if alert_metadata:
        st.json(alert_metadata)
    if graph_data:
        st.json(graph_data)


def render_evidence_ledger(transactions):
    """Renders the middle panel with DuckDB transaction tables and metric badges."""
    if st is None:
        return

    st.subheader("Deterministic Evidence Ledger")
    if transactions:
        st.dataframe(transactions)
    else:
        st.caption("No transactions loaded")


def render_dossier_panel(dossier):
    """Renders the right-side SAR narrative, audit logs, and action disposition buttons."""
    if st is None:
        return

    st.subheader("Audit-Ready Dossier")
    if dossier:
        st.text_area("SAR Narrative", dossier.get("sar_narrative", ""), height=240)
        st.json(dossier)
    else:
        st.write("No dossier generated.")

    st.button("Approve SAR & File")
    st.button("Escalate to Senior L2")
    st.button("Dismiss Alert as Benign")


def main():
    """Main Streamlit application entry point integrating the UI components and LangGraph execution."""
    if st is None:
        return

    st.title("Agentic AML Investigation Engine")
    alert_name = render_sidebar()
    render_context_panel(
        {"rule_triggered": "AML-HighVelocity", "subject_account_id": alert_name.split(":")[0].strip()},
        {"connected_entities": ["ACC-101", "ACC-901"], "shared_identifiers": []},
    )
    render_evidence_ledger([
        {"txn_id": "TXN-900001", "account_id": "ACC-101", "amount": 95000.0, "direction": "INFLOW"},
        {"txn_id": "TXN-900002", "account_id": "ACC-101", "amount": 42000.0, "direction": "OUTFLOW"},
    ])
    render_dossier_panel({
        "sar_narrative": "1. Subject Overview: The subject account shows suspicious rapid movement.\n2. Chronological Summary: Large inflow followed by disbursement.\n3. Method of Operation: Pass-through typology consistent with layered disbursement.\n4. Graph Findings: Shared identifiers and connection patterns indicate coordinated activity.\n5. Recommended Disposition: ESCALATE_L2.",
        "grounding_checks_passed": True,
    })


if __name__ == "__main__":
    main()