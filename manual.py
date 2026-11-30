import pandas as pd
import streamlit as st


def render():
    st.markdown(
        """
        <div class="hero-banner">
            <h2>📖 Platform User Manual, Standards Directory & Scoring Rubrics</h2>
            <p>Complete reference guide to all 12 standards, the 17-parameter QCS data dictionary, lookup scales, score numbers, and equations.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_guide, tab_qcs, tab_scales, tab_rubric, tab_stds = st.tabs([
        "🧭 User Manual & Formulas",
        "🗂️ 17-Parameter QCS Dictionary",
        "📐 QCS Lookup Scales (Tables 6–11)",
        "⚖️ ISO 55001 C × L Score Rubric",
        "🌐 12 International Standards",
    ])

    with tab_guide:
        st.subheader("How This Integrated Asset Management Platform Works")
        st.markdown(
            """
            #### 1. Persistent Excel Backend (`ADD_Backend.xlsx`)
            - **Single Source of Truth:** Every module reads from and writes directly to `ADD_Backend.xlsx`.
            - **Two-Building Scope:** Configured strictly for **Building A01** and **Building D03**.
            - **Data Entry & Editing (Home Page):**
              1. **P1–P17 Dashboard Form:** Enter asset attributes directly in the UI; records append immediately to `ADD_Backend.xlsx`.
              2. **Inline Table Editor:** Edit cells directly inside the live registry table and save changes back to `ADD_Backend.xlsx`.
              3. **Excel Upload:** Upload `.xlsx` sheets to append or replace rows in `ADD_Backend.xlsx`.

            ---

            #### 2. Framework 1 — 17-Parameter Data Completeness Score (DCS)
            Quantifies parameter completeness across three functional tiers:
            - **Tier 1 (Core & Spaces — 6 Parameters):** `P1 [1000]`, `P2 [1100]`, `P3 [1200]`, `P4 [5000]`, `P5 [5100]`, `P6 [5200]`
              $$DCS_{\\text{Tier 1}} = \\frac{\\text{Populated Tier 1 Fields}}{6} \\times 100\\%$$
            - **Tier 2 (Product & Technical Data — 5 Parameters):** `P7 [2000]`, `P8 [2100]`, `P9 [2200]`, `P10 [2300]`, `P11 [2400]`
              $$DCS_{\\text{Tier 2}} = \\frac{\\text{Populated Tier 2 Fields}}{5} \\times 100\\%$$
            - **Tier 3 (Basic O&M & Extended Lifecycle — 6 Parameters):** `P12 [3000]`, `P13 [3100]`, `P14 [3200]`, `P15 [4000]`, `P16 [4100]`, `P17 [4200]`
              $$DCS_{\\text{Tier 3}} = \\frac{\\text{Populated Tier 3 Fields}}{6} \\times 100\\%$$
            - **Overall DCS & Information Drop:**
              $$DCS_{\\text{Overall}} = \\frac{\\sum_{k=1}^{17} I_{k,\\text{populated}}}{17} \\times 100\\%, \\qquad \\text{Info Drop} = 100\\% - DCS_{\\text{Overall}}$$

            ---

            #### 3. Framework 2 — ISO 55001 Risk-Based Priority Index ($ACPI$) & Generalized Scenario A
            - **Risk Formula:** $ACPI_i = C_i \\times L_i \\in [1, 25]$ (zero arbitrary weights).
            - **Action Bands:**
              - **Critical (16–25):** Immediate Batch 1 priority
              - **High (10–15):** Active Batch 1 preventive maintenance
              - **Medium (5–9):** Routine scheduled PM up to technician cutoff
              - **Low (1–4):** Defer to Batch 2
            - **Generalized Resource-Constrained PM Scheduler:** Ranks all assets universally across every discipline descending by $ACPI_i$ (tie-breaking by higher $C_i$, then lower `Tech_Hrs` in QCS 3100) and assigns assets to **Batch 1** while cumulative technician hours $H_{\\text{cum}, k} \\le H_{\\max}$.

            ---

            #### 4. Framework 3 — Automated Warranty Claim Prevention Gate
            - **Effective Coverage Expiry:**
              $$T_{\\text{exp}, i} = \\max\\big(T_{\\text{DLP\\_exp}, i},\\; T_{\\text{inst}, i} + \\Delta T_{\\text{OEM}, i},\\; T_{\\text{AMC\\_exp}, i}\\big)$$
            - **Remaining Coverage Margin:** $\\Delta R_i(t) = T_{\\text{exp}, i} - t$ (in days).
            - **Gate Decision ($\\Phi_{\\text{claim}, i}(t)$):**
              - $\\Phi = 1$ (**LOCK OPEX**): When $\\Delta R_i(t) > 0$ and the fault is within covered scope $\\rightarrow$ route to free Vendor / DLP / AMC claim.
              - $\\Phi = 0$ (**APPROVE OPEX**): When $\\Delta R_i(t) \\le 0$ or excluded $\\rightarrow$ approve in-house OPEX repair.
              - **30-Day Renewal Alert:** Triggered automatically whenever $0 < \\Delta R_i(t) \\le 30$ days.
            """
        )

    with tab_qcs:
        st.subheader("Complete 17-Parameter QCS Asset Data Dictionary (Groups 1000–5000)")
        qcs_rows = [
            ("P1", "1000 Core Data (Tier 1: Core/Spatial)", "1000", "General Identification / Description", "ID / Code & Short Text", "Unique Asset ID & description"),
            ("P2", "1000 Core Data (Tier 1: Core/Spatial)", "1100", "Location", "Linked ID (Text) / List", "Building Block (A01 / D03), Floor Level & Room Code"),
            ("P3", "1000 Core Data (Tier 1: Core/Spatial)", "1200", "Classification or Category", "ID / Code & List", "Discipline Category & Uniclass 2015 code"),
            ("P4", "5000 Spaces & Room (Tier 1: Core/Spatial)", "5000", "Space Characteristics", "Short Text & Area (m²)", "Room functional use, floor area (m²), QCS Table 7 Standard (S1–S5)"),
            ("P5", "5000 Spaces & Room (Tier 1: Core/Spatial)", "5100", "Spatial Relationships", "Linked ID (Text)", "Parent system/zone connectivity & electrical feeder mapping"),
            ("P6", "5000 Spaces & Room (Tier 1: Core/Spatial)", "5200", "Space Requirements", "Short Text & List", "Environmental & standby redundancy requirement (N+0 vs. N+1)"),
            ("P7", "2000 Product Data (Tier 2: Product/Tech)", "2000", "Manufacture and Supply", "Short Text", "OEM Manufacturer brand, model number, serial number & supplier"),
            ("P8", "2000 Product Data (Tier 2: Product/Tech)", "2100", "Specifications", "Number & Short Text", "Technical capacity, voltage/phase & sub-specs"),
            ("P9", "2000 Product Data (Tier 2: Product/Tech)", "2200", "Geometry", "ID / Code & Length/Vol", "3D Revit/IFC GlobalId (GUID), LOD (100–400), or 2D Pin XY & dimensions"),
            ("P10", "2000 Product Data (Tier 2: Product/Tech)", "2300", "Warranties", "Date & Number", "Installation date, OEM warranty months, DLP expiry & AMC expiry"),
            ("P11", "2000 Product Data (Tier 2: Product/Tech)", "2400", "External References", "Hyperlink / URL", "Link to OEM product datasheet, drawings, or specification PDF"),
            ("P12", "3000 Basic O&M (Tier 3: O&M/Lifecycle)", "3000", "Certification / Compliance / Insurance", "Logic (Y/N) & Short Text", "Testing & commissioning (T&C) electrical/fire safety compliance status"),
            ("P13", "3000 Basic O&M (Tier 3: O&M/Lifecycle)", "3100", "Lifecycle and Maintenance", "Date & Number", "Commissioning date, service life, PM interval, Tech_Hrs & fault count"),
            ("P14", "3000 Basic O&M (Tier 3: O&M/Lifecycle)", "3200", "O&M External References", "Hyperlink / URL", "Link to O&M manual, SOP checklist, or digital work-order history log"),
            ("P15", "4000 Extended AM/FM (Tier 3: O&M/Lifecycle)", "4000", "Condition", "Number (1–5) & List", "Standardized 1–5 Condition Index Rating (QCS Table 8 / ISO 55001)"),
            ("P16", "4000 Extended AM/FM (Tier 3: O&M/Lifecycle)", "4100", "Risk", "Number & List", "ISO 55001 Consequence C_i (1–5) & Priority Score ACPI_i = C_i × L_i"),
            ("P17", "4000 Extended AM/FM (Tier 3: O&M/Lifecycle)", "4200", "Financial", "Currency (₹ INR)", "Capital replacement cost, quoted repair cost & cumulative O&M spend"),
        ]
        st.dataframe(
            pd.DataFrame(qcs_rows, columns=["Param", "QCS Group & Tier Mapping", "QCS Code", "QCS Property Type", "Data Type", "Definition"]),
            use_container_width=True,
            hide_index=True,
        )

    with tab_scales:
        st.subheader("QCS Appendix A Reference Scales (Tables 6 to 11)")
        c1, c2 = st.columns(2)

        with c1:
            st.markdown("**QCS Table 7: Functional Space Condition Standards (P4: 5000)**")
            st.dataframe(
                pd.DataFrame([
                    ("S5", "Highly Sensitive / Critical (Server Rooms, Substations, Exam Cell)", "C = 4 or 5"),
                    ("S4", "High Quality Working Env (Admin Offices, Seminar/Conf Halls)", "C = 3"),
                    ("S3", "Functionally-Focused (Engineering Labs, Lecture Classrooms)", "C = 3 or 4"),
                    ("S2", "Ancillary / Storage (Records Store, Corridors)", "C = 1"),
                    ("S1", "Dormant / Disposal", "C = 1"),
                ], columns=["Standard", "Plain-English Definition", "Consequence Mapping"]),
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("**QCS Table 10 & 11: Geometry Grades & LOD Matrix (P9: 2200)**")
            st.dataframe(
                pd.DataFrame([
                    ("Grade X", "3D Solids + Non-Graphical Data (Revit MEP Models)"),
                    ("Grade Y", "2D + Non-Graphical Data (Field-surveyed assets pinned to 2D CAD)"),
                    ("Grade Z", "2D Drafting Only"),
                    ("# / +", "# = Shop-model adjusted | + = Field-condition adjusted"),
                    ("LOD 100–200", "Generic symbolic representation / approximate size & location"),
                    ("LOD 300–350", "Specific object geometry + cross-system interfaces"),
                    ("LOD 400", "Full installation & fabrication detail"),
                ], columns=["Code / Level", "Meaning"]),
                use_container_width=True,
                hide_index=True,
            )

        with c2:
            st.markdown("**QCS Table 8: Physical Condition Index Ratings (P15: 4000)**")
            st.dataframe(
                pd.DataFrame([
                    ("QCS 5 (Excellent)", "ISO Grade 1: As new, no defects", "L = 1 (Rare <1%/yr)"),
                    ("QCS 4 (Good)", "ISO Grade 2: Minor superficial wear, no major PM needed", "L = 2 (Unlikely 1–5%/yr)"),
                    ("QCS 3 (Fair)", "ISO Grade 3: Average condition, functional, needs attention", "L = 3 (Possible 5–20%/yr)"),
                    ("QCS 2 (Poor)", "ISO Grade 4: Badly deteriorated, recurring faults", "L = 4 (Likely 20–50%/yr)"),
                    ("QCS 1 (Very Poor)", "ISO Grade 5: Failed / non-operational, unfit for use", "L = 5 (Almost Certain >50%/yr)"),
                ], columns=["QCS Index", "Physical Health State", "Likelihood Mapping"]),
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("**QCS Table 9: MEA Discipline Codes & Table 6: BEMIR Hazard Score**")
            st.dataframe(
                pd.DataFrame([
                    ("MEA Codes", "A=Architect | C=Civil | E=Electrical/ICT | F=Fire | H=Hydraulic | ID=Interior | M=Mechanical | S=Structural | TC=Trade Contractor | V=Vertical"),
                    ("BEMIR 1–25", "Negligible hazard (manage in-situ)"),
                    ("BEMIR 26–50", "Low hazard (periodic monitoring)"),
                    ("BEMIR 51–75", "Moderate hazard (controlled maintenance protocol)"),
                    ("BEMIR 76–100", "Hazardous (immediate specialist precaution required)"),
                ], columns=["Reference", "Scale Values & Meaning"]),
                use_container_width=True,
                hide_index=True,
            )

    with tab_rubric:
        st.subheader("Generalized ISO 55001 & QCS Lookup Rubric (All Asset Classes)")
        rubric_df = pd.DataFrame([
            (
                "1 — Low / Rare",
                "No operational impact (<₹10K / non-essential zone): Corridors, lobbies, storage rooms (QCS S1–S2), or any asset with full N+1 standby backup.",
                "Rare (<1%/yr): ISO Condition Grade 1 (Very Good / QCS Index 5). Newly commissioned (<25% of design life), active OEM warranty, 0 faults/yr.",
            ),
            (
                "2 — Medium / Unlikely",
                "Minor localized disruption (<4 hrs): Single-user spaces or pooled assets with partial/shared backup (QCS S3), such as individual cabins or modular desks.",
                "Unlikely (1–5%/yr): ISO Condition Grade 2 (Good / QCS Index 4). Minor cosmetic wear, routine PM up to date, no functional degradation.",
            ),
            (
                "3 — High / Possible",
                "Moderate room-level disruption (4–24 hrs): Single-unit teaching, admin, or lab spaces without local backup (QCS S4), such as lecture halls or primary printers.",
                "Possible (5–20%/yr): ISO Condition Grade 3 (Fair / QCS Index 3). Mid-life asset (40%–75% of design life), moderate wear, or 1–2 minor faults/yr.",
            ),
            (
                "4 — Critical / Likely",
                "Major mission-critical disruption (1–7 days): Core institutional hubs with zero backup (N+0) (QCS S5), such as Server Rooms, Exam Cell, or Wing Sub-DBs.",
                "Likely (20–50%/yr): ISO Condition Grade 4 (Poor / QCS Index 2). Impaired output, nearing end of useful life (≥75% of design life), recurring breakdowns (≥2–3/yr).",
            ),
            (
                "5 — Catastrophic / Almost Certain",
                "Campus/block-wide outage (>7 days) or life-safety hazard: Main utility/safety infrastructure feeding an entire block (QCS S5 + 5100 root node), such as Main Substations or Fire Alarm Panels.",
                "Almost Certain (>50%/yr): ISO Condition Grade 5 (Very Poor / QCS Index 1). Exceeded design life, severe physical/electrical defects, or imminent failure.",
            ),
        ], columns=["Rating Score", "Dimension 1: Consequence of Failure (C_i: 1–5)", "Dimension 2: Likelihood of Failure (L_i: 1–5)"])
        st.dataframe(rubric_df, use_container_width=True, hide_index=True)

    with tab_stds:
        st.subheader("Master Directory of All 12 International & National Standards")
        stds_df = pd.DataFrame([
            ("1. QCS Asset Information Requirements (July 2021)", "Queensland Govt. (Australia)", "Operational BIM handbook defining 17 asset property types (1000–5200), data types, condition standards (S1–S5), and LOD matrices.", "Core backbone of the 17-Parameter Asset Data Dictionary."),
            ("2. AS ISO 55000:2014 & ISO 55001:2024", "ISO & Standards Australia", "Global asset management standard mandating risk-based maintenance prioritization (Risk = Consequence × Likelihood).", "Powers Framework 2 (ACPI = C × L on 1–25 scale & 4 action bands)."),
            ("3. ISO 19650-1:2018 & ISO 19650-2:2018", "ISO", "Establishes Common Data Environment (CDE) workflows and Project Information Models (PIM) during design & construction.", "Governs baseline 3D Revit & 2D CAD models prior to handover."),
            ("4. ISO 19650-3:2020", "ISO", "Governs operational Asset Information Models (AIM) updated via maintenance trigger events.", "Provides the 3-Tier split and mandates live O&M log updates (3100–4200)."),
            ("5. ISO 19650-5:2020 & CPNI (UK)", "ISO & UK CPNI", "Security-minded BIM approach and Plain Language Questions (PLQs) for sensitive assets.", "Classifies high-security / mission-critical zones as Tier S5."),
            ("6. BS 1192-4:2014 (UK COBie) & ISO 19650-4", "BSI (UK)", "Relational spreadsheet/database schema linking Facility → Floor → Space → Zone → Type → Component.", "Structures spatial hierarchy (1000–1200, 5000–5200) & Handover Checklist."),
            ("7. BS 8536-1:2015 (Soft Landings)", "BSI (UK)", "Code of practice involving FM operational teams early to prevent handover data drops.", "Supports the 5-Gate Handover Protocol prior to final bill release."),
            ("8. Victorian Digital Asset Strategy (VDAS) & ABAB", "Office of Projects Victoria", "Defines the 4-layer Asset Property Pyramid (Core, Product, Basic O&M, Extended Lifecycle + Spaces).", "Explains static Tier 1 vs. dynamic cost-driving Tier 3 parameters."),
            ("9. Singapore BCA BIM Guide (2018)", "BCA Singapore", "Separates design consultant geometry/specs from contractor commissioning serials & warranties.", "Explains empirical information drop between raw BIM and operational AIM."),
            ("10. Uniclass 2015 (ISO 12006-2) & VBIS", "NBS (UK) & VBIS", "Hybrid standardized classification taxonomy across Products (Pr_), Systems (Ss_), and Spaces (SL_).", "Populates Parameter P3 [1200 Classification] cleanly across disciplines."),
            ("11. BIM Forum LOD Spec (2019)", "BIM Forum", "Defines geometric & non-graphic maturity from LOD 100 (symbolic) to LOD 400 (fabrication detail).", "Populates Parameter P9 [2200 Geometry] alongside QCS Table 10 Grades."),
            ("12. Queensland MMF & ASTM E2018", "Queensland Govt. & ASTM", "Defines Functional Condition Standards (S5–S1) and 1–5 Physical Condition Index Ratings.", "Links Space Criticality (5000) to Consequence C and Condition (4000) to Likelihood L."),
        ], columns=["Standard Code & Title", "Issuing Body", "Plain-English Meaning", "Role in Platform"])
        st.dataframe(stds_df, use_container_width=True, hide_index=True)