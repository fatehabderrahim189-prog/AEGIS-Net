# AEGIS-Net

**A Federated AI Security Framework for Industrial IoT Infrastructure**
Author: Fateh Abderrahim Boukhalfa — extension of the Sovereign AI Workforce platform

## What this is

A research prototype exploring federated anomaly detection for distributed industrial IoT sites: each simulated site trains a local model on its own (synthetic) traffic and shares only aggregate patterns — never raw data — with a coordination layer. Any high-risk finding requires explicit human confirmation before any defensive action, via a human approval gate.

**Current decision logic is a fixed threshold rule** (`anomaly_rate > 0.15` triggers a proposed action), not an LLM-based reasoning agent. Integrating a Claude-based decision layer is listed under Next Steps — see the full write-up for detail.

## Repository structure (flat — no subfolders)

```
AEGIS-Net/
├── main.py              # FastAPI coordination layer + human approval gate API
├── aegis_net_poc.py      # Standalone anomaly-detection proof of concept (no server needed)
├── index.html             # SOC-style operations dashboard (vanilla HTML/CSS/JS)
├── requirements.txt
└── AEGIS-Net_Project_Fateh.pdf   # Full project write-up
```

## Run it

**Proof of concept only (no server, fastest way to see it work):**
```bash
pip install -r requirements.txt
python aegis_net_poc.py
```

**Full backend + dashboard:**
```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Then open `index.html` directly in a browser, or serve it: `python3 -m http.server 8080`.

If the backend isn't running, the dashboard falls back to a clearly labeled **DEMO MODE** with simulated data — this is intentional, so the interface is demonstrable on its own.

## Status

- ✅ Proof-of-concept anomaly detection (`aegis_net_poc.py`): implemented and executed — see the write-up for real output.
- ✅ FastAPI backend + dashboard (`main.py`, `index.html`): implemented, runnable locally.
- 📝 Claude-based decision agent (replacing the current fixed threshold rule): planned, not yet implemented.
- 📝 Real inter-site (multi-process/multi-host) pattern sharing: currently simulated within a single backend process.

## Full write-up

See `AEGIS-Net_Project_Fateh.pdf` for the complete problem statement, architecture, proof-of-concept code and output, and next steps.

## Author

Fateh Abderrahim Boukhalfa, USTHB, Algiers, Algeria
