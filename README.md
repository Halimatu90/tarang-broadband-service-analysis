# Tarang Broadband — Service Analytics Platform (CivicPulse Release 1.0)

An end-to-end data engineering and service analytics platform built for **Tarang Broadband Private Limited** (Kochi, Thrissur, and Alappuzha) to track customer repeat complaints, standardized SLA resolution times, first-time resolution (FTR), and technician visit impact across 22 service areas.

## Business Objectives
* **Standardized SLA Resolution:** Measure resolution duration under a single agreed definition, separating `AWAITING CUSTOMER` time from active field operations time.
* **7-Day Repeat Complaint Tracking:** Link repeat fault tickets raised by the same customer (`CUST_ID`) for the same issue group within 7 days inclusive.
* **First-Time Resolution (FTR):** Track the share of resolved fault tickets not followed by a repeat complaint.
* **Operational & Budget Insights:** Identify top repeat-complaint areas and fault types, and quantify monthly technician visits saved if the worst 5 areas match the network average.

## Tech Stack
* **Language:** Python 3.11+
* **Storage & Query Engine:** DuckDB over Parquet
* **Data Processing & Validation:** pandas / Polars, pandera
* **Dashboard:** Streamlit
* **Reproducibility & CI:** Docker, GitHub Actions, pytest

## Repository Structure
```text
tarang-broadband-service-analysis/
├── .github/workflows/   # Automated CI checks and tests on pull requests
├── docs/
│   ├── design.md        # DuckDB table schemas, measures, and row-check reason codes
│   └── decision_log.md  # Project assumptions, open point resolutions, and design decisions
├── src/
│   ├── ingest/          # Monthly CSV ingestion, PII stripping, and validation checks
│   ├── transform/       # DuckDB SQL models for dimensions, facts, repeat chains, and daily summaries
│   └── app/             # Streamlit dashboard application
├── tests/               # Unit and data quality tests for validation rules and measures
├── Dockerfile           # Container setup for clean-machine reproducibility
├── requirements.txt     # Python dependencies
└── README.md

## Team Role Allocation

| Team Member | Responsibilities |
|---|---|
| Arvind | Loader, Checks |
| Hasneha | Warehouse, Measures |
| Halimatu | Dashboard, Report |


## Quick Start & Testing

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/Halimatu90/tarang-broadband-service-analysis.git](https://github.com/Halimatu90/tarang-broadband-service-analysis.git)
   cd tarang-broadband-service-analysis
