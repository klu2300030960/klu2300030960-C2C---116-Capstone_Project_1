# VPN risk dashboard

## Run inside the Ubuntu VM

Keep the project's existing FastAPI server running on port 8000. Open a second terminal in the extracted vpn-dashboard directory and run the following command.

    python3 serve.py

Open http://127.0.0.1:5173 in the VM browser. Python 3 and the compiled files in dist are sufficient. If the backend is stopped, open its original terminal and run the following commands.

    cd ~/vpn-security-prototype
    docker start vpn-mongodb
    source venv/bin/activate
    uvicorn app:app --host 127.0.0.1 --port 8000

## Demonstrate

1. The distribution shows the counts of LOW, MEDIUM, HIGH and CRITICAL events from /api/stats. The history window covers up to 500 records. Anomaly rate is flagged events divided by stored events, expressed as a percentage.
2. Click Simulate normal activity and Simulate suspicious activity. Each click calls your existing analysis endpoint once. FastAPI generates a simulated sample, scores it and saves it. The trend plots the most recent 20 returned scores since this page opened. Refresh statistics rereads the counts without generating an event.
3. The last simulation card shows the score and recommended action returned by FastAPI. The calculator uses the same formula on the displayed inputs. The backend uses full precision before rounding its inputs for display, so an occasional one-point difference near an integer boundary is possible.
4. To reproduce the screenshot example, open a fresh page. The calculator starts at 4/100. Select the anomaly checkbox to see the minimum score rise to 75. Calculator edits only affect the local scenario.

## Source and rebuild

src/main.tsx contains the React components, API requests, and typed data fields. src/risk.ts contains the scoring formula. serve.py serves the frontend and forwards the three API calls to FastAPI over loopback.

To rebuild after editing the TypeScript source, use Node.js 18 or newer with npm in this directory.

    npm ci
    npm run build

Reload the browser to load the new build.
