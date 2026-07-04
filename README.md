# AEGIS-Net
A Federated AI Security Framework for Industrial IoT Infrastructure
Author: Fateh — extension of the Sovereign AI Workforce platform

## Run it
1. cd backend && pip install -r requirements.txt
2. uvicorn main:app --reload --port 8000
3. Open frontend/index.html in a browser (or serve it: python3 -m http.server 8080)

## Structure
- backend/   FastAPI coordination layer + human approval gate API
- frontend/  SOC-style operations dashboard (vanilla HTML/CSS/JS)
- poc/       Standalone anomaly-detection proof of concept (runs with no server)

See AEGIS-Net_Project_Fateh.pdf for the full project write-up.
