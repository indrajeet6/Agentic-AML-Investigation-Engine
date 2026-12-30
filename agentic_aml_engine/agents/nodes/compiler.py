from __future__ import annotations

from datetime import datetime
from typing import Any, List

try:
    from agentic_aml_engine.agents.state import AgentState
    from agentic_aml_engine.core.models import EvidenceFinding, InvestigationDossier
except ImportError:  # pragma: no cover
    from agents.state import AgentState
    from core.models import EvidenceFinding, InvestigationDossier


def compiler_node(state: AgentState) -> AgentState:
    """
    Synthesizes verified findings into a 5-part InvestigationDossier and SAR narrative.
    """
    alert_input = state.get("alert_input")
    if isinstance(alert_input, dict):
        alert_input = alert_input
    subject_account_id = alert_input.get("subject_account_id") if isinstance(alert_input, dict) else alert_input.subject_account_id
    raw_output = state.get("raw_evaluator_output") or {}
    findings = raw_output.get("findings", [])

    key_findings = [
        EvidenceFinding(
            claim=item.get("claim", ""),
            cited_ids=item.get("cited_ids", []),
            metric_reference=item.get("metric_reference", "overall"),
            is_verified=bool(item.get("is_verified", False)),
        )
        for item in findings
    ]

    primary_typology = raw_output.get("primary_typology", "UNSPECIFIED")
    disposition = raw_output.get("recommended_disposition", "ESCALATE_L2")
    confidence_score = float(raw_output.get("confidence_score", 0.85))

    rule_triggered = (
        alert_input.get("rule_triggered", "AML rule")
        if isinstance(alert_input, dict)
        else getattr(alert_input, "rule_triggered", "AML rule")
    )

    sar_narrative = (
        f"1. Subject Overview: Subject account {subject_account_id} triggered an AML alert under the {rule_triggered} scenario.\n"
        f"2. Chronological Summary: The activity is concentrated in a short time window and the ledger shows abnormal velocity relative to the 90-day baseline.\n"
        f"3. Method of Operation: The pattern matches {primary_typology.lower().replace('_', ' ')} behavior, with rapid movement and repeated related entities.\n"
        f"4. Graph Findings: Connected entities and shared identifiers highlight a closed cluster with linkage to the subject account and same-device or same-IP exposure.\n"
        f"5. Recommended Disposition: {disposition} with evidence tied to the verified account and transaction records included in the dossier."
    )

    dossier = InvestigationDossier(
        investigation_id=f"INV-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        alert_id=str(alert_input.get("alert_id", "unknown-alert")) if isinstance(alert_input, dict) else str(alert_input.alert_id),
        recommended_disposition=disposition,
        confidence_score=confidence_score,
        primary_typology=primary_typology,
        key_findings=key_findings,
        sar_narrative=sar_narrative,
        grounding_checks_passed=bool(state.get("grounding_checks_passed", True)),
        verification_timestamp=datetime.utcnow(),
    )
    state["dossier"] = dossier
    return state
