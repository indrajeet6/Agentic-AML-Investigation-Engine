# Agentic AML Investigation Engine

An auditable, multi-agent Anti-Money Laundering (AML) investigation reference architecture built with **LangGraph**,
**DuckDB**, **NetworkX**, **Pydantic**, and **Streamlit**.

It demonstrates how regulated financial institutions can combine deterministic SQL analytics, 2-hop entity graph
traversal, PII sanitization, and a strict database-backed grounding gate to compress manual alert triage into
structured, compliance-ready SAR narratives without sacrificing auditability.

> **Disclaimer:** Built entirely on synthetic transaction data (500 generated accounts) as a personal reference
> architecture. Contains no proprietary institutional data, rules, or intellectual property.

## System Architecture

```mermaid
flowchart LR
    A["Synthetic Ledger (DuckDB / SQLite · 500 Accounts)"] --> B["Hydrator Node (Alert + Ledger Metrics)"]
    A --> C["NetworkX Graph Engine (2-Hop Entity & Shared Device/IP)"]
    C --> B
    B --> D["PII Sanitizer & Evaluator Node (LangGraph + Pydantic)"]
    D --> E["Deterministic Grounding Gate (Verifies Cited IDs & Amounts)"]
    E -->|"Verified"| F["Compiler Node (Audit Dossier & SAR Narrative)"]
    E -->|"Unsupported Claim Blocked"| D
    F --> G["Streamlit Investigator Dashboard (Human-in-the-Loop Disposition)"]
```

## 1. Business Logic for Compliance Teams

Financial crime investigators spend a disproportionate share of alert-handling time manually stitching together
transaction histories, counterparty linkages, and velocity patterns across disconnected systems.

This engine consolidates those signals into a single, auditable investigation pipeline seeded with 500 synthetic
accounts and three classic AML typologies:

- **`ACC-101` - Rapid Pass-Through / Quick Disbursement:** High-velocity inflows followed by near-immediate outbound
  transfers across linked accounts.
- **`ACC-102` - Structuring / Smurfing:** Repeated transactions structured below regulatory reporting thresholds.
- **`ACC-103` - Circular Mule Ring:** Coordinated circular fund movement linked by shared device and IP fingerprints.

Instead of asking an LLM to guess whether an account is suspicious, the pipeline computes deterministic ledger metrics
and 2-hop graph context first, masks PII, validates every cited transaction ID and dollar amount against the database,
and only then compiles a Suspicious Activity Report (SAR) draft for investigator review.

## 2. Product & Governance Trade-offs

Building AI for financial crime is primarily a governance and precision problem, not a prompt engineering problem. Four
intentional product decisions shape this architecture:

- **Deterministic SQL + Graph Over Pure RAG:** Vector search cannot reliably compute velocity windows, pass-through
  ratios, or multi-hop mule rings. **DuckDB** computes exact ledger aggregations, **NetworkX** extracts 2-hop entity and
  shared-device topology, and **LangGraph** orchestrates state and narrative synthesis. The LLM never invents math.
- **Hard Grounding Gate (Zero Hallucinated Citations):** Before a dossier can be compiled, the `grounding_gate` node
  checks every account ID, transaction ID, and amount cited by the `evaluator` against the underlying database records,
  blocking unsupported claims from reaching an investigator.
- **SR 11-7 & Model Risk Governance Alignment:** Every conclusion in the final SAR narrative maps back to structured
  Pydantic contracts and inspectable evidence tables, supporting repeatable model validation and regulatory audit
  trails.
- **Path to Tier-1 Enterprise Production:** Scaling this reference architecture to bank production requires four
  additional layers:
    1. **Security & Privacy:** Enterprise PII tokenization, role-based access control (RBAC), and zero-data-retention
       model endpoints.
    2. **Streaming & Scale:** Event-driven alert ingestion (Kafka) backed by warehouse-scale analytical and graph
       stores.
    3. **Human-in-the-Loop Controls:** Mandatory L1/L2 investigator sign-off and immutable audit logs prior to
       regulatory SAR filing.
    4. **Continuous Evaluation:** Golden-dataset regression suites tracking false-negative rates, grounding-gate
       rejection rates, and typology drift.

## 3. Sample Investigation Output

<details>
<summary>View sample generated dossier structure (ACC-101: Rapid Pass-Through)</summary>

```json
{
  "subject_account_id": "ACC-101",
  "rule_triggered": "AML-HighVelocity",
  "grounding_checks_passed": true,
  "sar_narrative": [
    "1. Subject Overview: Subject account exhibits rapid fund movement consistent with pass-through behavior.",
    "2. Chronological Summary: Large inflow (TXN-900001) followed by rapid partial disbursement (TXN-900002).",
    "3. Method of Operation: Pass-through typology consistent with layered disbursement.",
    "4. Graph Findings: 2-hop entity graph highlights linked counterparty accounts and shared identifiers.",
    "5. Recommended Disposition: ESCALATE_L2."
  ],
  "investigator_actions": ["Approve SAR & File", "Escalate to Senior L2", "Dismiss Alert as Benign"]
}
```

</details>

## 4. Repository Structure

```text
Agentic-AML-Investigation-Engine/
├── agentic_aml_engine/
│   ├── agents/
│   │   ├── nodes/
│   │   │   ├── hydrator.py        # Loads alert context, DuckDB ledger metrics & 2-hop graph
│   │   │   ├── evaluator.py       # Typology assessment & structured Pydantic findings
│   │   │   ├── grounding_gate.py  # Deterministic verification of cited IDs & amounts
│   │   │   └── compiler.py        # Generates audit-ready dossier & 5-part SAR narrative
│   │   ├── state.py               # Shared LangGraph state schema
│   │   └── workflow.py            # Stateful LangGraph pipeline orchestration
│   ├── core/
│   │   ├── config.py              # Environment-based LLM provider config (Gemini / OpenAI)
│   │   ├── database.py            # DuckDB (+ SQLite fallback) & 500-account synthetic seeder
│   │   └── models.py              # Pydantic data contracts across workflow stages
│   ├── graph/
│   │   └── entity_graph.py        # NetworkX 2-hop entity & shared device/IP graph builder
│   ├── utils/
│   │   └── pii_sanitizer.py       # PII masking before logging or LLM exposure
│   └── app.py                     # 3-panel Streamlit investigator dashboard
├── requirements.txt
├── LICENSE
└── README.md
```

## 5. Quickstart (Local Execution)

**Recommended environment:** 64-bit **Python 3.13** (pre-built binary wheels for DuckDB and `zstandard` avoid C++
build-tool issues on Windows).

```powershell
git clone https://github.com/indrajeet6/Agentic-AML-Investigation-Engine.git
cd Agentic-AML-Investigation-Engine

# Create and activate virtual environment (Windows)
py -3.13 -m venv .venv313
.\.venv313\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Configure an optional LLM key by copying `agentic_aml_engine/.env.example` to `agentic_aml_engine/.env` and adding your
`GEMINI_API_KEY` or `OPENAI_API_KEY`.

Launch the Streamlit investigator dashboard:

```powershell
streamlit run agentic_aml_engine/app.py
```

## License

MIT License. See [LICENSE](LICENSE) for details.
