# SymbioNet AI: Autonomous Industrial Symbiosis & Thermal Exergy Grid
*Unlocking the Hidden $136B Waste Heat Market via Physics-Grounded Multi-Agent Networks and Autonomous B2B Telemetry Loops*

---

## 📌 Elevator Pitch
SymbioNet AI is an AI-native industrial ecology orchestrator that standardizes raw boiler logs, matches high-grade thermal waste streams with nearby regional facilities, audits project financial viability under strict hurdle rates, and drafts automated outbound commercial proposals—grounded in real-world thermodynamics and seasonal dead-state calculations.

---

## 💡 The Problem
Over **50% of all industrial energy input** is lost as waste heat, escaping directly through chimney stacks, blowdown water streams, and exhaust vents. Capturing and reusing this energy could save industries billions of dollars and dramatically reduce global carbon emissions. 

However, implementing **Industrial Symbiosis** (connecting waste heat from one plant to the thermal needs of another) is notoriously difficult:
1. **Unstructured Data Logs:** Plant operations record telemetry across disparate, unstructured operator sheets.
2. **Thermodynamic Hallucinations:** Large Language Models (LLMs) cannot calculate physical properties or economics reliably on their own; they hallucinate flow rates, heat capacities, and energy potentials.
3. **Complex Capital Audit Loops:** Sinks must be matched by distance, thermodynamic compatibility, infrastructure costs (CapEx), and strict corporate payback periods (hurdle rates).

---

## 🛠️ The Solution: SymbioNet AI
SymbioNet AI solves this through a coordinated, physics-enforced multi-agent system built on the Google AI stack:

```
[Unstructured Logs] 
         │
         ▼
 1. Ingestion Agent (Pydantic / SI Standardization)
         │
         ▼
 2. Optimization Agent (Thermodynamic Grounding & BQ Spatial Sinks)
         │
         ▼
 3. Commercial Negotiation Agent (CapEx & Payback Audit Engine)
         │
         ├─── Rejects (Payback > 5 Years) ───► Loop Back (Radius & Sink Constraints)
         │
         └─── Approves (Payback <= 5 Years) ──► Outbound Pitch + Compliance Telemetry
```

### 🧠 The Core Multi-Agent Architecture
1. **Thermodynamic Ingestion Agent (Component 1):** Takes unstructured operator boiler sheets, extracts raw temperature, pressure, flow, and chemistry readings, converts them into standard SI units ($K$, $Pa$, $\text{kg/s}$), and runs mass-balance validation to detect system leaks.
2. **Systemic Optimization Agent (Component 2):** Queries regional industrial heat sinks (via Google Cloud BigQuery spatial queries with local mock fallbacks) and applies Second Law thermodynamics to calculate the available exergy flow rate ($\dot{E}_x$).
3. **Commercial Negotiation Agent (Component 3):** Dynamically computes infrastructure costs (CapEx), annual energy cost offsets (utility savings), and simple payback periods. It then uses Gemini to draft tailored, B2B pitch proposals.
4. **Iterative Self-Correction & Reflection Loop (Component 5):** When a matched project fails a strict corporate hurdle rate (e.g., payback period > 5.0 years), the Auditor Agent rejects the match and passes physical constraints back to the Optimizer Agent (e.g., "Restrict search radius to 2.0 miles"). The Optimizer runs again to locate a closer, viable sink.
5. **Environmental Grounding & Telemetry Core (Component 6):** Eliminates static variables by adjusting the atmospheric dead-state temperature ($T_0$) dynamically across seasonal months (May, June, July, and August 2026). This calculates the actual degradation in available exergy and platform revenue during hot summer months.

---

## ⚙️ Grounded Physics & Deterministic Economics
To ensure absolute reliability, SymbioNet enforces physical laws directly in Python, passing these grounded numbers to Gemini to compile strategic text rather than letting the LLM calculate math:

### 1. The Second Law of Thermodynamics (Exergy Rate)
The available rate of useful work ($\dot{E}_x$) is calculated as:
$$\dot{E}_x = \dot{m} \cdot c_p \cdot \left( (T - T_0) - T_0 \ln\left(\frac{T}{T_0}\right) \right)$$
*Where:*
* $\dot{m}$ is the mass flow rate ($\text{kg/s}$)
* $c_p$ is the specific heat capacity ($\text{kJ/kg-K}$), dynamically mapped to the fluid phase (Liquid: $4.184$, Steam: $1.996$, Flue Gas: $1.005$)
* $T$ is the source waste stream temperature ($K$)
* $T_0$ is the seasonal ambient dead-state temperature ($K$)

### 2. Logistics & Commercial Economics
* **CapEx:** Calculated based on pipeline trenching distance and thermal integration:
  $$\text{CapEx} = (\text{Distance in Miles} \times \$180,000) + \$45,000$$
* **Annual Savings:** Based on thermal energy displacement valued at an industrial utility rate:
  $$\text{Annual Savings} = \dot{E}_x \times 8,000\text{ hours/year} \times \$0.07/\text{kWh}$$
* **Payback Period:**
  $$\text{Payback Period (Years)} = \frac{\text{CapEx}}{\text{Annual Savings}}$$

---

## 📈 XPRIZE Evaluation Criteria Alignment

### 1. Business Viability (15% Platform Success Fee Model)
SymbioNet charges a **15% platform success fee** on all saved utility costs. The system computes month-by-month financial projections across the hackathon timeline (May – August 2026), accounting for ambient dead-state shifts. For example, in May ($15^\circ\text{C}$), the temperature gradient is wider than in July ($26^\circ\text{C}$), causing a predictable seasonal drop in exergy output and platform fee revenue, which is dynamically captured in our reports.

### 2. AI-Native Operations (Detailed System Telemetry)
The system outputs structured compliance JSON files detailing:
* **Agent Executions:** Exact running duration, iteration count, and status.
* **Token Tracking:** Exact input/output token consumption per agent step.
* **GCP Infrastructure Integration:** Prepared for BigQuery data ingestion and Google Cloud Run deployment.

### 3. Category Impact (Professional Services & Job Creation)
SymbioNet serves as a virtual B2B energy development firm. It maps industrial neighborhoods into co-located thermal grids, driving down utility costs, cutting localized carbon emissions, and creating regional green infrastructure construction jobs.

---

## 💻 Technical Stack & Repo Structure
* **Backend:** Python 3.11/3.14, Pydantic v2 (Validation), `google-genai` (Gemini 2.5 Flash / 3.5 Flash integrations), `pytest` (19 test unit coverage).
* **Frontend:** Premium responsive glassmorphic HTML/Vanilla CSS/JavaScript UI featuring real-time stream parsing, interactive simulation consoles, and Chart.js ROI charts.
* **Databases:** Google Cloud BigQuery API connection with robust local dictionary fallback.

---

## 🚀 Execution & Results
* **100% Passing Tests:** All 19 unit tests pass in 1.59 seconds, validating conversions, mass balances, exergy math, audit critique loops, and telemetry reports.
* **Autonomous Success:** For a mock paper mill boiler log:
  * **Continuous Blowdown (BD-03):** Originally matched to a refinery pre-heater (4.8 miles, 16.23-yr payback). Rejected by the auditor. Iterated to an agricultural greenhouse (2.5 miles, 8.84-yr payback). Rejected. Settled on the municipal district heating grid (1.2 miles, **4.66-yr payback**). **Approved!**
  * **Flue Gas Stack (FG-02):** Settled on the agribusiness grain dryer (1.8 miles, **2.22-yr payback**). **Approved!**
  * **Total Projected Platform Success Fee Revenue (May - Aug 2026):** **$52,530.52 USD**.
