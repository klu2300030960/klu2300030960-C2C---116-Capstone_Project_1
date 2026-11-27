# AI-Driven Adaptive VPN Security

A simulated VPN telemetry dashboard built with React, TypeScript, FastAPI, MongoDB and scikit-learn. The backend samples handshake gap, transmit rate, receive rate and packet rate. An Isolation Forest trained on 300 simulated normal samples flags unusual observations. The dashboard plots risk distribution and the most recent simulations and includes a what-if calculator.

## Source provenance

The vpn-dashboard directory contains the React and TypeScript frontend used in the Ubuntu demo. Lines 1–180 of app.py are transcribed from the terminal screenshots. The remaining HTML, CSS and JavaScript for the dark dashboard on port 8000 were recreated from the browser screenshots. The startup instructions assume a local MongoDB service. The exact Python package versions used on the VM were unavailable.

The original stats endpoint reads MongoDB records newest first and selects the final row for latest_event. This selects the oldest returned MongoDB record. Both dashboards use the response from the simulation request to display the event just generated.

## Run on Ubuntu

From the repository root, create the Python environment and start the API.

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app:app --host 127.0.0.1 --port 8000

The API uses the local MongoDB service on port 27017. On the original VM, start the existing container with docker start vpn-mongodb. On a new Docker installation, create a local database with the following command.

    docker run -d --name vpn-mongodb -p 127.0.0.1:27017:27017 -v vpn-mongo-data:/data/db mongo:8.0

When MongoDB is unavailable the backend uses telemetry.json. In a second terminal in the repository root run the compiled React dashboard.

    python3 vpn-dashboard/serve.py

Open http://127.0.0.1:5173 in Ubuntu. Use the simulation buttons to generate samples and refresh the graphs. src files inside vpn-dashboard contain the editable TypeScript. See vpn-dashboard/README.md for build instructions.

## Risk scoring

Handshake gap contributes up to 40 points (cap 900), combined traffic up to 35 (cap 16000), and packet rate up to 25 (cap 1500). The integer total ranges from 0 to 100. A flagged anomaly sets a minimum score of 75. Low starts at 0, Medium at 40, High at 70 and Critical at 90. The displayed actions are recommendations. WireGuard keys and live connection data are unnecessary for this simulation.
