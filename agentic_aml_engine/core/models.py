from datetime import datetime
from typing import Any, Dict, List, Optional

try:
    from pydantic import BaseModel, Field
except ImportError:  # pragma: no cover - optional dependency
    class BaseModel:
        def __init__(self, **data: Any):
            for key, value in data.items():
                setattr(self, key, value)

        def model_dump(self):
            return dict(self.__dict__)

    def Field(default: Any = None, **_: Any) -> Any:
        return default


class Transaction(BaseModel):
    txn_id: str
    account_id: str
    counterparty_id: str
    amount: float
    currency: str = "USD"
    timestamp: datetime
    rail: str
    direction: str


class AlertInput(BaseModel):
    alert_id: str
    timestamp: datetime
    rule_triggered: str
    subject_account_id: str
    trigger_txn_id: str


class LedgerMetrics(BaseModel):
    rolling_90d_volume: float
    rolling_90d_avg_amount: float
    burst_velocity_ratio: float
    outflow_to_inflow_ratio: float
    sub_threshold_txns_count: int


class GraphContext(BaseModel):
    connected_entities: List[str]
    shared_identifiers: List[dict]
    circular_loops_detected: bool


class EvidenceFinding(BaseModel):
    claim: str
    cited_ids: List[str]
    metric_reference: str
    is_verified: bool = False


class InvestigationDossier(BaseModel):
    investigation_id: str
    alert_id: str
    recommended_disposition: str
    confidence_score: float
    primary_typology: str
    key_findings: List[EvidenceFinding]
    sar_narrative: str
    grounding_checks_passed: bool = False
    verification_timestamp: datetime