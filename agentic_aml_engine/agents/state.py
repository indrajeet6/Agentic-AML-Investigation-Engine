from typing import Any, List, Optional, TypedDict

try:
    from agentic_aml_engine.core.models import AlertInput, GraphContext, InvestigationDossier, LedgerMetrics
except ImportError:  # pragma: no cover
    from core.models import AlertInput, GraphContext, InvestigationDossier, LedgerMetrics


class AgentState(TypedDict, total=False):
    alert_input: AlertInput
    db_path: Optional[str]
    ledger_metrics: Optional[LedgerMetrics]
    graph_context: Optional[GraphContext]
    hydrated_transactions: Optional[List[dict]]
    raw_evaluator_output: Optional[dict]
    grounding_checks_passed: bool
    grounding_mismatches: Optional[List[str]]
    retry_count: int
    dossier: Optional[InvestigationDossier]
