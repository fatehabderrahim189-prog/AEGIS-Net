"""
AEGIS-Net Backend — Multi-Site Federated Security API

Author: Fateh
Part of: Sovereign AI Workforce extension (Security Agent)

Run locally with:
    pip install fastapi uvicorn scikit-learn pandas numpy
    uvicorn main:app --reload --port 8000

Endpoints:
    GET  /sites                     -> list all monitored sites + status
    GET  /sites/{site_id}/pattern   -> shareable anomaly pattern for one site
    GET  /alerts                    -> alerts pending human approval
    POST /alerts/{alert_id}/approve -> human confirms a defensive action
    POST /alerts/{alert_id}/reject  -> human rejects a defensive action
    GET  /health                    -> service liveness check
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Literal

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

app = FastAPI(
    title="AEGIS-Net API",
    description="Federated AI Security Framework for Industrial IoT — multi-site coordination layer",
    version="0.1.0",
)

# Allow the local dashboard (any origin, since this is a demo/portfolio deployment)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

HIGH_RISK_THRESHOLD = 0.15


# --------------------------------------------------------------------------
# Local Security Agent (one per industrial site) — same logic as the PoC,
# each instance trains ONLY on its own synthetic site data.
# --------------------------------------------------------------------------
class LocalSecurityAgent:
    def __init__(self, site_id: str, seed: int, anomaly_bias: float = 0.05):
        self.site_id = site_id
        self.seed = seed
        self.anomaly_bias = anomaly_bias
        self.scaler = StandardScaler()
        self.model = IsolationForest(contamination=max(0.01, anomaly_bias),
                                      random_state=seed, n_estimators=200)
        self._features: pd.DataFrame | None = None
        self._fit()

    def _synthetic_traffic(self, n: int = 1500) -> pd.DataFrame:
        rng = np.random.default_rng(self.seed)
        n_anom = max(1, int(n * self.anomaly_bias))
        n_norm = n - n_anom

        packets = np.concatenate([
            rng.normal(500, 50, n_norm),
            rng.normal(3000, 800, n_anom),
        ])
        latency = np.concatenate([
            rng.normal(20, 5, n_norm),
            rng.normal(150, 40, n_anom),
        ])
        connections = np.concatenate([
            rng.integers(1, 5, n_norm),
            rng.integers(20, 60, n_anom),
        ])
        df = pd.DataFrame({
            "packet_rate": packets,
            "latency_ms": latency,
            "active_connections": connections,
        })
        return df.sample(frac=1, random_state=self.seed).reset_index(drop=True)

    def _fit(self) -> None:
        self._features = self._synthetic_traffic()
        scaled = self.scaler.fit_transform(self._features)
        self.model.fit(scaled)

    def pattern(self) -> dict:
        """Aggregate-only statistics — the only thing shared centrally."""
        scaled = self.scaler.transform(self._features)
        scores = self.model.decision_function(scaled)
        raw = self.model.predict(scaled)
        anomaly_rate = float(np.mean(np.where(raw == -1, 1, 0)))
        return {
            "site_id": self.site_id,
            "mean_anomaly_score": round(float(np.mean(scores)), 4),
            "anomaly_rate": round(anomaly_rate, 4),
            "n_samples_seen": int(len(self._features)),
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }


# --------------------------------------------------------------------------
# In-memory simulated fleet: three industrial sites with different risk levels
# --------------------------------------------------------------------------
AGENTS: dict[str, LocalSecurityAgent] = {
    "Site-Algiers-01": LocalSecurityAgent("Site-Algiers-01", seed=1, anomaly_bias=0.04),
    "Site-Riyadh-01": LocalSecurityAgent("Site-Riyadh-01", seed=2, anomaly_bias=0.06),
    "Site-Xian-01": LocalSecurityAgent("Site-Xian-01", seed=3, anomaly_bias=0.22),  # deliberately high-risk demo site
}

# Alerts pending human approval (the Human Approval Gate queue)
ALERTS: dict[str, dict] = {}


class AlertDecision(BaseModel):
    decided_by: str = "unspecified"


def _refresh_alerts() -> None:
    """Re-evaluate every site's pattern and (re)raise alerts above threshold."""
    for site_id, agent in AGENTS.items():
        p = agent.pattern()
        if p["anomaly_rate"] > HIGH_RISK_THRESHOLD:
            existing = next((a for a in ALERTS.values()
                              if a["site_id"] == site_id and a["status"] == "pending"), None)
            if not existing:
                alert_id = str(uuid.uuid4())[:8]
                ALERTS[alert_id] = {
                    "alert_id": alert_id,
                    "site_id": site_id,
                    "anomaly_rate": p["anomaly_rate"],
                    "recommendation": f"Isolate affected network segment at {site_id}.",
                    "status": "pending",  # pending | approved | rejected
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "decided_at": None,
                    "decided_by": None,
                }


@app.on_event("startup")
def startup() -> None:
    _refresh_alerts()


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------
@app.get("/health")
def health():
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


@app.get("/sites")
def list_sites():
    _refresh_alerts()
    sites = []
    for site_id, agent in AGENTS.items():
        p = agent.pattern()
        p["status"] = "high_risk" if p["anomaly_rate"] > HIGH_RISK_THRESHOLD else "nominal"
        sites.append(p)
    return {"sites": sites, "high_risk_threshold": HIGH_RISK_THRESHOLD}


@app.get("/sites/{site_id}/pattern")
def site_pattern(site_id: str):
    agent = AGENTS.get(site_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Unknown site '{site_id}'")
    return agent.pattern()


@app.get("/alerts")
def list_alerts(status: Literal["pending", "approved", "rejected", "all"] = "pending"):
    _refresh_alerts()
    if status == "all":
        return {"alerts": list(ALERTS.values())}
    return {"alerts": [a for a in ALERTS.values() if a["status"] == status]}


@app.post("/alerts/{alert_id}/approve")
def approve_alert(alert_id: str, decision: AlertDecision):
    alert = ALERTS.get(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    if alert["status"] != "pending":
        raise HTTPException(status_code=409, detail=f"Alert already {alert['status']}")
    alert["status"] = "approved"
    alert["decided_by"] = decision.decided_by
    alert["decided_at"] = datetime.now(timezone.utc).isoformat()
    return alert


@app.post("/alerts/{alert_id}/reject")
def reject_alert(alert_id: str, decision: AlertDecision):
    alert = ALERTS.get(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    if alert["status"] != "pending":
        raise HTTPException(status_code=409, detail=f"Alert already {alert['status']}")
    alert["status"] = "rejected"
    alert["decided_by"] = decision.decided_by
    alert["decided_at"] = datetime.now(timezone.utc).isoformat()
    return alert
