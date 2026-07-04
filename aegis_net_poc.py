"""
AEGIS-Net: Federated AI Security Framework for Industrial IoT
Proof-of-Concept: Local Anomaly Detection Module

Author: Fateh
Part of: Sovereign AI Workforce extension (Security Agent)

This module simulates the "local learning" layer of AEGIS-Net.
Each industrial site runs this module independently on its own
network traffic logs. Only the resulting anomaly PATTERNS
(not raw data) would be shared with the central coordination layer
in the full federated design.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


def generate_synthetic_iiot_traffic(n_samples: int = 2000, seed: int = 42) -> pd.DataFrame:
    """
    Generates synthetic Industrial IoT network traffic for demonstration.
    In production, this would be replaced by real packet/flow logs
    (e.g., from Zeek, Suricata, or PLC telemetry).
    """
    rng = np.random.default_rng(seed)

    normal_packets = rng.normal(loc=500, scale=50, size=int(n_samples * 0.95))
    normal_latency = rng.normal(loc=20, scale=5, size=int(n_samples * 0.95))
    normal_connections = rng.integers(1, 5, size=int(n_samples * 0.95))

    anomaly_packets = rng.normal(loc=3000, scale=800, size=int(n_samples * 0.05))
    anomaly_latency = rng.normal(loc=150, scale=40, size=int(n_samples * 0.05))
    anomaly_connections = rng.integers(20, 60, size=int(n_samples * 0.05))

    packets = np.concatenate([normal_packets, anomaly_packets])
    latency = np.concatenate([normal_latency, anomaly_latency])
    connections = np.concatenate([normal_connections, anomaly_connections])
    true_label = np.array([0] * len(normal_packets) + [1] * len(anomaly_packets))

    df = pd.DataFrame({
        "packet_rate": packets,
        "latency_ms": latency,
        "active_connections": connections,
        "true_anomaly": true_label,
    })
    return df.sample(frac=1, random_state=seed).reset_index(drop=True)


class LocalSecurityAgent:
    """
    Simulates one AEGIS-Net node: a single industrial site's
    local anomaly detection agent. Trains only on local data.
    """

    def __init__(self, site_id: str, contamination: float = 0.05):
        self.site_id = site_id
        self.scaler = StandardScaler()
        self.model = IsolationForest(
            contamination=contamination,
            random_state=42,
            n_estimators=200,
        )

    def fit(self, features: pd.DataFrame) -> None:
        scaled = self.scaler.fit_transform(features)
        self.model.fit(scaled)

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        scaled = self.scaler.transform(features)
        # IsolationForest: -1 = anomaly, 1 = normal -> convert to 1/0
        raw = self.model.predict(scaled)
        return np.where(raw == -1, 1, 0)

    def extract_shareable_pattern(self, features: pd.DataFrame) -> dict:
        """
        Returns only aggregate statistics (the 'pattern'), never raw records.
        This is what would be sent to the central coordination layer
        in the full federated architecture.
        """
        scores = self.model.decision_function(self.scaler.transform(features))
        return {
            "site_id": self.site_id,
            "mean_anomaly_score": float(np.mean(scores)),
            "anomaly_rate": float(np.mean(self.predict(features))),
            "n_samples_seen": len(features),
        }


class HumanApprovalGate:
    """
    Mirrors the human-approval-gate invariant from Sovereign AI Workforce.
    No automated defensive action is executed without explicit confirmation.
    """

    HIGH_RISK_THRESHOLD = 0.15  # anomaly rate above which action is proposed

    @staticmethod
    def evaluate(pattern: dict) -> dict:
        if pattern["anomaly_rate"] > HumanApprovalGate.HIGH_RISK_THRESHOLD:
            return {
                "action_required": True,
                "recommendation": (
                    f"Site {pattern['site_id']}: anomaly rate "
                    f"{pattern['anomaly_rate']:.2%} exceeds threshold. "
                    f"Recommend isolating affected segment. "
                    f"AWAITING HUMAN CONFIRMATION before any action."
                ),
            }
        return {"action_required": False, "recommendation": "Nominal. No action needed."}


def run_demo():
    print("=" * 70)
    print("AEGIS-Net Proof of Concept — Local Anomaly Detection")
    print("=" * 70)

    data = generate_synthetic_iiot_traffic()
    features = data[["packet_rate", "latency_ms", "active_connections"]]

    agent = LocalSecurityAgent(site_id="Site-Algiers-01")
    agent.fit(features)

    predictions = agent.predict(features)
    accuracy = np.mean(predictions == data["true_anomaly"])
    print(f"\nDetection accuracy vs. synthetic ground truth: {accuracy:.2%}")

    pattern = agent.extract_shareable_pattern(features)
    print("\nShareable pattern (sent to coordination layer, NOT raw data):")
    for k, v in pattern.items():
        print(f"  {k}: {v}")

    decision = HumanApprovalGate.evaluate(pattern)
    print("\nHuman Approval Gate decision:")
    print(f"  Action required: {decision['action_required']}")
    print(f"  {decision['recommendation']}")


if __name__ == "__main__":
    run_demo()
