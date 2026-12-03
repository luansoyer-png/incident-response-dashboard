# Incident Response Dashboard

A **SOC / Incident Response** web dashboard built with **Python (FastAPI + SQLite)**, **JavaScript**, **HTML**, and **CSS**. Supports incident registration, severity classification, evidence tracking, status workflow, chronological response timelines, search/filtering, and **JSON/CSV** report exports.

---

## Screenshot

![Incident Response Dashboard](docs/screenshots/incident-response-dashboard.png)

---

## Features

- **Incident creation & triage** across 6 initial categories (`Phishing`, `Acesso não autorizado`, `Malware suspeito`, `Vazamento de dados`, `Tentativa de força bruta`, `Configuração insegura`).
- **Severity levels** (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`) and **lifecycle statuses** (`OPEN`, `INVESTIGATING`, `CONTAINED`, `RESOLVED`, `CLOSED`).
- **Response timeline** recording analyst actions (`TRIAGE`, `ANALYSIS`, `CONTAINMENT`, `ERADICATION`, `RECOVERY`, `LESSONS_LEARNED`) and automatic status-change entries.
- **Full-text search & combined filters** (category, severity, status).
- **JSON & CSV report exports**.
- **Defensive web practices:** parameterized SQLite queries, XSS-safe DOM rendering (`textContent`), and HTTP security headers (`CSP`, `X-Content-Type-Options`, `X-Frame-Options`).

---

## Installation & Usage

```bash
git clone https://github.com/luansoyer-png/incident-response-dashboard.git
cd incident-response-dashboard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
# Open http://127.0.0.1:8000
```

---

## Automated Tests

```bash
pytest -v
```

---

## Known Limitations & Future Improvements

- Single-user local lab mode (no multi-analyst authentication yet).
- Future improvements: RBAC authentication, SLA tracking, MTTR charts, and direct alert ingestion from `soc-log-analyzer` and `phishing-detector`.

---

## License

MIT — see [LICENSE](LICENSE).
