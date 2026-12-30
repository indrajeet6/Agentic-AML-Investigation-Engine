from typing import Optional, TypedDict

try:
    from agentic_aml_engine.core.models import AlertInput, GraphContext, InvestigationDossier, LedgerMetrics
except ImportError:  # pragma: no cover
    from core.models import AlertInput, GraphContext, InvestigationDossier, LedgerMetrics

class AgentState(TypedDict):
    alert_input: AlertInput
    ledger_metrics: Optional[LedgerMetrics]
    graph_context: Optional[GraphContext]
    raw_evaluator_output: Optional[dict]
    grounding_checks_passed: bool
    retry_count: int
    dossier: Optional[InvestigationDossier]