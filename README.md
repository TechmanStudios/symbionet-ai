# SymbioNet AI — The Autonomous Industrial Ecology Orchestrator

SymbioNet AI is an AI-native B2B platform designed to operationalize **Industrial Symbiosis**—the core principle of industrial ecology where waste streams, byproducts, or low-grade exergy from one industrial facility serve as the feedstock or input for a nearby facility.

This repository implements the first three core agent components of SymbioNet AI:
1. **The Thermodynamic Ingestion Agent** (Component 1)
2. **The Systemic Optimization Agent** (Component 2)
3. **The Commercial Negotiation Agent** (Component 3)

---

## 1. Multi-Agent Architecture

```
                                      [ Unstructured Logs ]
                                                │
                                                ▼
                                   [ Ingestion Agent (Gemini) ]
                                                │
                                                ▼
                                   [ SI Unit Standardization ]
                                                │ (Kelvin, Pascals, kg/s)
                                                ▼
                                   [ Mass Balance Validation ]
                                                │
                                                ▼ (Waste Streams)
                                 [ Systemic Optimization Agent ]
                                                │
                       ├─► Query BigQuery Regional Sinks (GCloud)
                       ├─► Pre-Filter (Second Law & Substance Fit)
                       ├─► Calculate Thermal Exergy Engine (kW)
                       └─► Select Optimal Symbiotic Match (Gemini)
                                                │
                                                ▼ (Thermal Match)
                                 [ Commercial Negotiation Agent ]
                                                │
                       ├─► Compute Logistics Project Finance (Python)
                       └─► Draft ROI Case & Outreach Email (Gemini)
                                                │
                                                ▼
                                   [ Structured B2B Proposal ]
```

---

## 2. The Physics & Finance Backbones

To ensure engineering validity and financial precision without letting the LLM hallucinate metrics, SymbioNet AI couples deterministic formulas with AI-native synthesis:

### A. Mass Balance Conservation (Component 1)
$$\sum \dot{m}_{in} = \sum \dot{m}_{out}$$
The Ingestion Agent aggregates total mass flow rates of all inlet and outlet streams. A discrepancy exceeding $1.5\%$ of total inflow triggers telemetry alerts indicating leaks or metering faults.

### B. Thermal Exergy Flow Rate (Component 2)
Exergy ($\dot{E}_x$) tracks the physical capacity of a stream to perform useful work relative to an environmental dead-state ($T_0 = 298.15\text{ K}$):
$$\dot{E}_x = \dot{m} \cdot c_p \cdot \left( (T - T_0) - T_0 \ln\left(\frac{T}{T_0}\right) \right)$$
Where:
- $\dot{m}$ is the standardized mass flow rate ($\text{kg/s}$).
- $c_p$ is the substance-specific heat capacity ($\text{kJ/kg-K}$), dynamically selected:
  - Water/Feedwater/Blowdown: $4.184\text{ kJ/kg-K}$
  - Steam: $2.0\text{ kJ/kg-K}$
  - Flue Gas: $1.05\text{ kJ/kg-K}$
  - Air: $1.005\text{ kJ/kg-K}$
- $T$ is the operational stream temperature ($\text{K}$).

### C. Logistics Economics & Financial Projections (Component 3)
Calculates deterministic baseline project metrics to anchor B2B proposals:
* **Infrastructure Capital Expenditure ($CapEx$):** Assumes \$180,000 per mile for insulated thermal piping + \$45,000 base cost for heat exchanger unit installation:
  $$CapEx = (\text{Distance} \times 180,000) + 45,000$$
* **Annual Revenue/Savings ($S_{annual}$):** Assuming a standard industrial operational year of $8,000\text{ hours}$ and an energy utility cost of \$0.07 per kWh equivalent:
  $$S_{annual} = \dot{E}_x \times 8,000 \times 0.07$$
* **Simple Payback Period:**
  $$\text{Payback} = \frac{CapEx}{S_{annual}}$$

---

## 3. Project File Structure

```
SymbioNet_AI/
├── data/
│   └── mock_boiler_log.txt      # Mock unstructured boiler room log
├── src/
│   ├── __init__.py
│   ├── config.py                # Environment configuration loading
│   ├── schemas.py               # Pydantic schemas for Gemini & SI profiles
│   └── agents/
│       ├── __init__.py
│       ├── thermo_ingest.py     # Thermodynamic Ingestion Agent
│       ├── systemic_optimization.py # Systemic Optimization Agent
│       └── commercial_negotiation.py # Commercial Negotiation Agent
├── tests/
│   ├── __init__.py
│   ├── test_thermo_ingest.py    # Pytest unit tests for parser
│   ├── test_systemic_optimization.py # Pytest unit tests for exergy & BQ
│   └── test_commercial_negotiation.py # Pytest unit tests for economics & B2B
├── .env.example
├── .gitignore
├── requirements.txt            # Project dependencies (incl. google-cloud-bigquery)
├── run_parser.py                # Component 1 CLI runner
├── run_optimizer.py            # Component 2 CLI runner
├── run_pipeline.py             # End-to-end multi-agent CLI pipeline runner
└── README.md                    # This document
```

---

## 4. Setup and Installation

This project requires **Python 3.11+** and the **`uv`** package manager.

### A. Create Environment and Install Dependencies
```bash
# Navigate to the repository
cd SymbioNet_AI

# Create virtual environment
uv venv

# Activate virtual environment
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Windows (CMD):
.venv\Scripts\activate.bat
# Linux/macOS:
source .venv/bin/activate

# Install dependencies
uv pip install -r requirements.txt
```

### B. Environment Configuration
Copy the env example file and populate it with your Google AI Studio API key:
```bash
cp .env.example .env
```
Open `.env` and set your key:
```env
GEMINI_API_KEY=AIzaSy...
GEMINI_MODEL=gemini-2.5-flash
```

---

## 5. Running the Tests

To verify that the ingestion calculations, exergy computations, database querying fallbacks, Second Law filters, and logistics economics work perfectly:
```bash
python -m pytest
```

---

## 6. Execution CLI Tools

### A. Thermodynamic Ingestion Parser (Component 1)
Parses unstructured boiler logs, standardizes units, checks mass-balances, and prints the profile:
```bash
python run_parser.py
```

### B. Multi-Agent Optimization Matcher (Component 2)
Evaluates thermodynamic compatibility and exergy recovery against regional industrial sinks database:
```bash
python run_optimizer.py
```

### C. End-to-End Symbiotic Pipeline (Component 3)
Runs the entire three-agent pipeline sequentially, standardizing physical variables, matching regional database sinks, computing project finance parameters, and outputting B2B outreach proposals:
```bash
python run_pipeline.py
```

---

## 7. Web Application & SaaS Deployment

SymbioNet AI comes with a built-in FastAPI web server that serves a high-fidelity, interactive dashboard and exposes the orchestrator API.

### A. Run Locally
To run the server locally:
```bash
python app.py
```
Then visit `http://localhost:8000` in your web browser.

### B. Deploying to Render.com
We have included a `render.yaml` blueprint for instant deployment to Render:

1. **Push your code** to GitHub or GitLab.
2. **Go to Render.com** and sign in.
3. Click **New +** and select **Blueprint**.
4. Connect your SymbioNet AI repository.
5. In the blueprint config:
   - Render automatically parses `render.yaml`.
   - Set the `GEMINI_API_KEY` environment variable in the Render Dashboard's Environment settings.
6. Click **Approve** to deploy your live AI-native SaaS Web Service.

Render will build the application using your `requirements.txt` file and run it using Uvicorn.

