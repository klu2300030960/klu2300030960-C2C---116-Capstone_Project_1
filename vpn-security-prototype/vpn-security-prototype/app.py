from fastapi import FastAPI
from pymongo import MongoClient
from fastapi.responses import HTMLResponse
from sklearn.ensemble import IsolationForest
from datetime import datetime
import random
import json
import os

app = FastAPI(title="AI-Driven Adaptive VPN Security")

HISTORY = "telemetry.json"

# MongoDB connection
mongo_client = MongoClient(
    "mongodb://127.0.0.1:27017/",
    serverSelectionTimeoutMS=3000,
)
events_collection = mongo_client["vpn_security"]["telemetry_events"]



# Train the Isolation Forest using simulated normal VPN behaviour.
training_data = [
    [
        random.uniform(5, 60),
        random.uniform(50, 500),
        random.uniform(50, 500),
        random.uniform(10, 100),
    ]
    for _ in range(300)
]

model = IsolationForest(contamination=0.05, random_state=42)
model.fit(training_data)


def generate_telemetry(mode="normal"):
    if mode == "anomaly":
        handshake_gap = random.uniform(300, 900)
        tx_rate = random.uniform(2000, 8000)
        rx_rate = random.uniform(2000, 8000)
        packet_rate = random.uniform(500, 1500)
    else:
        handshake_gap = random.uniform(5, 60)
        tx_rate = random.uniform(50, 500)
        rx_rate = random.uniform(50, 500)
        packet_rate = random.uniform(10, 100)

    features = [[handshake_gap, tx_rate, rx_rate, packet_rate]]

    prediction = int(model.predict(features)[0])
    anomaly_score = float(model.decision_function(features)[0])
    anomaly = prediction == -1

    risk_score = min(
        100,
        max(
            0,
            int(
                (min(handshake_gap, 900) / 900) * 40
                + (min(tx_rate + rx_rate, 16000) / 16000) * 35
                + (min(packet_rate, 1500) / 1500) * 25
            ),
        ),
    )

    if anomaly:
        risk_score = max(risk_score, 75)

    if risk_score >= 90:
        risk_level = "CRITICAL"
        action = "Quarantine / deny access"
    elif risk_score >= 70:
        risk_level = "HIGH"
        action = "Trigger Step-Up MFA"
    elif risk_score >= 40:
        risk_level = "MEDIUM"
        action = "Request additional verification"
    else:
        risk_level = "LOW"
        action = "Allow session"

    return {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "peer": "demo-peer-01",
        "handshake_gap": round(handshake_gap, 2),
        "tx_rate": round(tx_rate, 2),
        "rx_rate": round(rx_rate, 2),
        "packet_rate": round(packet_rate, 2),
        "anomaly": anomaly,
        "anomaly_score": round(anomaly_score, 4),
        "risk_score": risk_score,
        "risk_level": risk_level,
        "recommended_action": action,
    }


def save_event(event):
    # Save to MongoDB first.
    try:
        events_collection.insert_one(dict(event))
        return
    except Exception as exc:
        print(f"MongoDB save failed; using JSON fallback: {exc}")

    # Preserve the existing JSON storage as a fallback.
    history = get_history()
    history.append(event)

    with open(HISTORY, "w") as file:
        json.dump(history[-500:], file, indent=2)


def get_history():
    # Read persistent events from MongoDB.
    try:
        return list(
            events_collection.find(
                {},
                {"_id": 0},
            ).sort("_id", -1).limit(500)
        )
    except Exception as exc:
        print(f"MongoDB read failed; using JSON fallback: {exc}")

    # Fall back to the existing JSON history.
    if not os.path.exists(HISTORY):
        return []

    try:
        with open(HISTORY, "r") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return []


@app.get("/api/analyze/{mode}")
def analyze(mode: str):
    if mode not in ("normal", "anomaly"):
        return {"error": "Use normal or anomaly"}

    event = generate_telemetry(mode)
    save_event(event)
    return event


@app.get("/api/stats")
def stats():
    history = get_history()

    return {
        "vpn_interface": "wg0",
        "vpn_status": "Check separately with sudo wg show",
        "total_events": len(history),
        "anomalies": sum(e.get("anomaly", False) for e in history),
        "critical_events": sum(
            e.get("risk_level") == "CRITICAL" for e in history
        ),
        "risk_distribution": {
            level: sum(e.get("risk_level") == level for e in history)
            for level in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
        },
        "latest_event": history[-1] if history else None,
    }


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Adaptive VPN Security Dashboard</title>
<style>
body {
    margin: 0;
    padding: 35px;
    /* The remaining dashboard template is reconstructed from the browser screenshots. */
    font: 16px/1.5 Arial, sans-serif;
    color: #f1f5f9;
    background: #101827;
}
main { max-width: 1000px; margin: auto; }
h1 { color: #60a5fa; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 14px; }
.cards div { background: #1e293b; border-radius: 12px; padding: 20px; }
strong { display: block; font-size: 28px; margin-top: 6px; }
nav { margin: 25px 0 15px; display: flex; flex-wrap: wrap; gap: 10px; }
button { border: 0; border-radius: 7px; padding: 14px 18px; color: white; font-weight: bold; cursor: pointer; background: #3b82f6; }
button:first-child { background: #22c55e; color: #071c11; }
button:nth-child(2) { background: #ef4444; }
button:disabled { opacity: .6; }
pre { background: #020617; padding: 20px; border-radius: 10px; overflow: auto; }
</style>
</head>
<body><main>
<h1>AI-Driven Adaptive VPN Security</h1>
<p>WireGuard concept → Telemetry → Isolation Forest → Risk Scoring → Security Action</p>
<section class="cards">
<div>Total Events<strong id="total">—</strong></div>
<div>Detected Anomalies<strong id="flags">—</strong></div>
<div>Critical Events<strong id="critical">—</strong></div>
<div>VPN Interface<strong id="iface">—</strong></div>
</section>
<nav>
<button data-mode="normal">Simulate Normal Activity</button>
<button data-mode="anomaly">Simulate Suspicious Activity</button>
<button>Refresh Dashboard</button>
</nav>
<h2>Latest Analysis</h2>
<p id="status" role="status">Ready for demonstration.</p>
<pre id="analysis">Click a button to analyse simulated VPN telemetry.</pre>
<h2>Risk Distribution</h2><pre id="distribution">Loading…</pre>
<p>Prototype note: activity is simulated. The dashboard does not automatically block VPN connections or trigger real MFA.</p>
</main>
<script>
const byId = id => document.getElementById(id);
const buttons = Array.from(document.querySelectorAll("button"));
async function read(path) {
    const response = await fetch(path, {cache: "no-store"});
    if (!response.ok) throw new Error("Request failed (" + response.status + ")");
    return response.json();
}
async function update(mode) {
    buttons.forEach(button => button.disabled = true);
    try {
        if (mode) {
            const event = await read("/api/analyze/" + mode);
            byId("analysis").textContent = JSON.stringify(event, null, 2);
            byId("status").textContent = "Analysis completed.";
        }
        const stats = await read("/api/stats");
        byId("total").textContent = stats.total_events;
        byId("flags").textContent = stats.anomalies;
        byId("critical").textContent = stats.critical_events;
        byId("iface").textContent = stats.vpn_interface;
        byId("distribution").textContent = JSON.stringify(stats.risk_distribution, null, 2);
    } catch (err) {
        byId("status").textContent = err.message;
    } finally {
        buttons.forEach(button => button.disabled = false);
    }
}
buttons.forEach(button => button.onclick = () => update(button.dataset.mode));
update();
</script></body></html>
"""
