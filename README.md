# Integrated Asset Management Platform — Prototype Dashboard (OELP P143)

**Department of Civil Engineering, Indian Institute of Technology (IIT) Palakkad**  
**Project ID:** P143 — *Field Deployment and Validation of an Integrated Asset Management Platform*  
**Team:** Chaitanya (`102301035`) & Chanakya (`102301027`)  
**Faculty Mentor:** Dr. Ram V G

---

## Overview

Campus facility teams often deal with asset information scattered across 3D Revit/BIM models, 2D CAD layouts, separate spreadsheets, and paper purchase files. Answering even a basic operational question—such as *"Is the air conditioner in this room still under warranty?"* or *"Which critical asset should an engineer service first today?"*—requires manual cross-checking.

In this Open-Ended Lab Project (OELP), we conducted room-level field verification across **Dr. APJ Abdul Kalam Block (`A01`)** and **Saraswati Block (`D03`)**, prepared a standardized standalone **Asset Data Dictionary (ADD)** in Microsoft Excel (`ADD_Backend.xlsx`) ready for future import into a main asset management software platform, and built a modular **Python Streamlit prototype dashboard** to demonstrate how structured ADD data powers active decision-support workflows:

1. **Data Completeness Score (DCS)** auditing and an Engineering Works Department (EWD) handover checklist.
2. **ISO 55001 Risk-Based Prioritization (`ACPI = C × L`)** paired with **trade-specific daily maintenance scheduling (DMM + DSM)**.
3. **Automated Warranty Status Checks** (`Active`, `Expiring Soon`, or `Expired`).

> **Scope Note:** The consolidated ADD was prepared separately in Microsoft Excel for future software integration rather than uploaded directly into a commercial platform. Where real campus operational records (such as exact installation dates, condition logs, or warranty expiry dates) were unavailable, clearly labeled illustrative sample data is included in `ADD_Backend.xlsx` to test the frameworks end to end.

---

## Folder Structure

Place all dashboard modules and the Excel backend inside a single `Dashboard/` folder. `app.py` automatically detects `ADD_Backend.xlsx` in the same directory—no manual file upload is required between pages.

```text
Dashboard/
├── app.py              # Main entry point, dark theme, Excel auto-loader & page router
├── home.py             # Home page: live editable Excel ADD table & Add New Asset form
├── dcs.py              # Framework 1: Data Completeness Score (DCS) audit & charts
├── acpi.py             # Framework 2 & 3: ISO 55001 ACPI, DMM/DSM scheduler & warranty status
├── manual.py           # Built-in User Manual, formulas & standards reference guide
└── ADD_Backend.xlsx    # Standalone Excel Asset Data Dictionary (Buildings A01 & D03)
```

---

## Quick Start

### 1. Prerequisites
- Python 3.9 or higher
- Required Python packages: `streamlit`, `pandas`, `openpyxl`

### 2. Install Dependencies
```bash
pip install streamlit pandas openpyxl
```

### 3. Run the Dashboard
```bash
cd Dashboard
streamlit run app.py
```

The app will open automatically in your browser (default: `http://localhost:8501`) and load `ADD_Backend.xlsx` from the `Dashboard/` folder.

---

## Core Frameworks & Theory

### 1. Standalone Excel Asset Data Dictionary (ADD)
Guided by international asset information standards, required asset parameters are organized flexibly into three broad groups so EWD can adapt the exact field list by building and asset class:
- **Core & Spatial Details:** Unique Asset ID, building/floor/room location, discipline, space characteristics, upstream spatial relationships, and backup availability (`N+0` / `N+1`).
- **Technical & Product Specifications:** Make, model, serial number, capacity/electrical specs, geometry/dimensions, warranty terms, and datasheet links.
- **Operational & Lifecycle Attributes:** Compliance certificates, maintenance frequency & standard task hours, O&M manuals, physical condition rating, and risk inputs.

### 2. Data Completeness Score (DCS)
Measures handover data readiness for every asset and across each parameter group:

$$\text{DCS} = \left(\frac{\text{Populated Applicable Parameters}}{\text{Total Required Applicable Parameters}}\right) \times 100\%$$

Each field is evaluated as **Complete**, **Missing** (blank cells are always counted as Missing until verified), **Invalid**, or **N/A** (genuinely not applicable to that asset class, excluded from the denominator). Assets at `100%` pass the handover gate; incomplete rows are flagged so EWD knows exactly what is missing.

### 3. ISO 55001 Risk-Based Priority Index (ACPI) & Trade-Specific Daily Scheduling
Each asset is scored on two 1–5 scales with zero arbitrary weights:
- **Consequence (`C`, 1–5):** Operational and safety impact of failure (based on room criticality and backup availability, using the highest impact across dimensions).
- **Likelihood (`L`, 1–5):** Probability of failure based on physical condition rating and service age.

$$\text{ACPI} = C \times L \quad (\text{Range: } 1\text{ to }25)$$

| ACPI Band | Score Range | Recommended EWD Action |
| :--- | :---: | :--- |
| **Critical** | `16–25` | Immediate priority, close monitoring, backup planning |
| **High** | `10–15` | Active preventive maintenance and regular condition checks |
| **Medium** | `5–9` | Routine planned preventive maintenance |
| **Low** | `1–4` | Minimal oversight; safe to defer when capacity is tight |

**Trade-Specific Daily Scheduling (DMM + DSM):**
- **Domain Mapping Matrix (DMM):** Maps each asset discipline (`HVAC`, `Electrical`, `IT & Computing`, `Printers / MFDs`, `Plumbing / Fire Safety`, `Civil / Furniture`) to its **Responsible Engineer** so technicians only see assets matching their trade skills.
- **Design Structure Matrix (DSM) Check:** Uses spatial relationship links (e.g., `A01-EL-01` feeds `A01-AC-01`) to flag upstream asset dependencies.
- **Daily Capacity Cutoff:** Each engineer selects their name, enters their actual available hours for the day (e.g., `6.0 hrs`), and receives an ACPI-ranked **"Do Today"** checklist—automatically deferring lower-priority tasks once the daily hour cap is reached.

### 4. Automated Warranty Status Check
Checks all recorded coverage layers—**Contractor DLP Expiry**, **OEM Warranty Expiry** (`Install Date + Warranty Months`), and **AMC Expiry**—and computes the effective expiry date:

$$T_{\text{exp}} = \max\left(T_{\text{DLP}}, \; T_{\text{Install}} + \Delta T_{\text{OEM}}, \; T_{\text{AMC}}\right)$$

$$\Delta R = T_{\text{exp}} - T_{\text{Today}} \quad (\text{days})$$

- **Active Warranty:** $\Delta R > 30$ days
- **Expiring Soon:** $0 < \Delta R \le 30$ days (renewal alert)
- **Warranty Expired:** $\Delta R \le 0$ days

---

## Worked Example (`A01-AC-01` from `ADD_Backend.xlsx`)

Tracing **2.0 TR Precision Split AC (`A01-AC-01`)** in Building `A01` Ground Floor Server Room:

1. **Excel Input:** Discipline `HVAC`, Backup `N+0 (Zero Backup)`, Upstream Link `Fed by A01-EL-01`, Standard PM Time `3.0 hrs`, Install Date `2020-03-15`, OEM Warranty `12 months`, AMC Expiry `2027-04-30`.
2. **DCS Audit:** All applicable parameters populated $\rightarrow$ **`100.0%` (PASS — Handover Ready)**.
3. **ACPI Score:** Server Room with zero backup (`C = 4`) + Very Poor condition (`L = 5`) $\rightarrow$ **`ACPI = 20` (Critical)**, ranked **#1** in HVAC.
4. **DMM + DSM Daily Schedule:** Mapped to **Eng. B (HVAC)** with upstream panel `A01-EL-01` (`ACPI = 20`) flagged. With `6.0 hrs` available today, `A01-AC-01` (`3.0 hrs`) is **Task #1 — Do Today** and `D03-AC-01` (`ACPI = 16`, `3.0 hrs`) is **Task #2 — Do Today (Cap Reached)**, while lower-priority ACs defer to the next shift.
5. **Warranty Status:** OEM warranty expired (`2021-03-15`), but AMC runs until `2027-04-30` $\rightarrow$ **`Active Warranty (AMC)`**.

---

## Standards & References

- [ISO 19650-3:2020](https://committee.iso.org/sites/tc59/home/news/content-left-area/news-and-updates/new-standard-for-more-efficient.html) — Operational phase BIM information management & Asset Information Requirements (AIR)
- [BS 1192-4 (UK COBie)](https://knowledge.bsigroup.com/articles/harmonize-digitize-and-rationalize-exchange-information-confidently-with-bs) — Structured spreadsheet exchange of handover asset information
- [Victorian Digital Asset Strategy (VDAS)](https://www.vic.gov.au/victorian-digital-asset-strategy) & [BCA Singapore BIM Guide](https://www.scribd.com/document/557183348/BIM-Guide-for-Asset-Information-Delivery) — Asset data dictionary design principles
- QCS Asset Information Requirements (AIR, 2021) — Parameter grouping and 1–5 Condition Index
- [ISO 55001:2024 Asset Criticality & Risk Management](https://www.glocertinternational.com/resources/guides/iso-55001-asset-criticality-and-risk-management/) — Risk-based maintenance prioritization
- Danilovic, M., & Browning, T. R. (2007) — *Managing complex product development projects with design structure matrices and domain mapping matrices* (DMM & DSM)

---

## Way Forward

- Import the finalized `ADD_Backend.xlsx` into IIT Palakkad's main asset management software platform.
- Embed the DCS, ACPI, DMM/DSM daily scheduling, and warranty status workflows directly inside that platform.
- Pair asset IDs with physical QR/barcode tags for fast mobile field inspections and updates.
