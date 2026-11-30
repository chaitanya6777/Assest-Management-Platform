from datetime import date
import pandas as pd
import plotly.express as px
import streamlit as st
from app import ALLOWED_BUILDINGS


DEFAULT_ENGINEER_DMM = [
    {"Discipline": "Electrical", "Responsible_Engineer": "Eng. A (Electrical)", "Std_Man_Hours": 3.0},
    {"Discipline": "HVAC", "Responsible_Engineer": "Eng. B (HVAC & Mechanical)", "Std_Man_Hours": 2.5},
    {"Discipline": "Plumbing / Fire Safety", "Responsible_Engineer": "Eng. C (Plumbing & Fire)", "Std_Man_Hours": 3.0},
    {"Discipline": "IT & Computing", "Responsible_Engineer": "Eng. D (IT & Office Systems)", "Std_Man_Hours": 1.5},
    {"Discipline": "Printers / MFDs", "Responsible_Engineer": "Eng. D (IT & Office Systems)", "Std_Man_Hours": 1.5},
    {"Discipline": "Civil / Furniture (FF&E)", "Responsible_Engineer": "Eng. E (Civil & Works)", "Std_Man_Hours": 0.5},
]


def get_acpi_band(score: int) -> str:
    if score >= 16:
        return "Critical (16–25)"
    elif score >= 10:
        return "High (10–15)"
    elif score >= 5:
        return "Medium (5–9)"
    return "Low (1–4)"


def _check_active_warranty(row: pd.Series, ref_date: date) -> tuple[bool, str]:
    """Checks OEM, DLP, and AMC expiry dates to identify vendor-covered assets."""
    candidates = []
    if "Install_Date" in row and pd.notna(row["Install_Date"]):
        months = int(pd.to_numeric(row.get("OEM_Warranty_Months", 0), errors="coerce") or 0)
        if months > 0:
            oem_exp = (pd.Timestamp(row["Install_Date"]) + pd.DateOffset(months=months)).date()
            candidates.append(("OEM Warranty", oem_exp))
    if "DLP_Expiry_Date" in row and pd.notna(row["DLP_Expiry_Date"]):
        candidates.append(("EPC DLP", pd.Timestamp(row["DLP_Expiry_Date"]).date()))
    if "AMC_Expiry_Date" in row and pd.notna(row["AMC_Expiry_Date"]):
        candidates.append(("Service AMC", pd.Timestamp(row["AMC_Expiry_Date"]).date()))

    if not candidates:
        return False, "Out of Warranty"

    layer, latest_exp = max(candidates, key=lambda x: x[1])
    if (latest_exp - ref_date).days > 0:
        return True, f"Active ({layer})"
    return False, f"Expired ({layer})"


def render():
    st.markdown(
        """
        <div class="hero-banner">
            <h2>⚠️ Framework 2: ISO 55001 Risk Priority (ACPI) & Engineer Shift Scheduler</h2>
            <p>Maps assets to Responsible Engineers via a Domain Mapping Matrix (DMM) and prioritizes daily maintenance queues within each engineer's available man-hours using <code>ACPI<sub>i</sub> = C<sub>i</sub> × L<sub>i</sub></code>.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.latex(r"ACPI_i = C_i \times L_i \in [1, 25] \quad \text{where } C_i \in \{1..5\},\; L_i \in \{1..5\}")

    df = st.session_state["add_df"].copy()
    if df.empty:
        st.warning("No assets found in `ADD_Backend.xlsx`. Please add assets or upload an Excel sheet on the Home page first.")
        return

    # Initialize editable DMM (Discipline -> Responsible Engineer & Standard Man-Hours)
    if "engineer_dmm" not in st.session_state:
        st.session_state["engineer_dmm"] = pd.DataFrame(DEFAULT_ENGINEER_DMM)

    dmm_df = st.session_state["engineer_dmm"].copy()
    eng_lookup = dict(zip(dmm_df["Discipline"], dmm_df["Responsible_Engineer"]))
    hrs_lookup = dict(zip(dmm_df["Discipline"], pd.to_numeric(dmm_df["Std_Man_Hours"], errors="coerce").fillna(2.0)))

    # Core Risk & Responsibility Mapping
    df["Consequence_C"] = pd.to_numeric(df["Consequence_C"], errors="coerce").fillna(3).astype(int)
    df["Likelihood_L"] = pd.to_numeric(df["Likelihood_L"], errors="coerce").fillna(3).astype(int)
    df["ACPI_Score"] = df["Consequence_C"] * df["Likelihood_L"]
    df["Action_Band"] = df["ACPI_Score"].apply(get_acpi_band)

    if "Responsible_Engineer" not in df.columns:
        df["Responsible_Engineer"] = df["Discipline"].map(eng_lookup).fillna("Eng. F (General Maintenance)")
    else:
        df["Responsible_Engineer"] = df["Responsible_Engineer"].fillna(
            df["Discipline"].map(eng_lookup).fillna("Eng. F (General Maintenance)")
        )

    df["Std_Task_Hrs"] = df["Discipline"].map(hrs_lookup).fillna(2.0)

    # Evaluate Warranty Status for optional vendor offloading
    ref_date = date.today()
    warranty_info = df.apply(lambda r: _check_active_warranty(r, ref_date), axis=1)
    df["Is_Under_Warranty"] = [w[0] for w in warranty_info]
    df["Warranty_Coverage"] = [w[1] for w in warranty_info]

    # Top Filters (Building, Responsible Engineer, Action Band)
    f1, f2, f3 = st.columns(3)
    bldg_filter = f1.selectbox("Building-Wise Filter", ["All Buildings"] + ALLOWED_BUILDINGS, key="acpi_bldg")
    eng_list = sorted(df["Responsible_Engineer"].dropna().astype(str).unique().tolist())
    eng_filter = f2.selectbox("Responsible Engineer (DMM)", ["All Engineers"] + eng_list, key="acpi_eng")
    band_filter = f3.selectbox(
        "Action Band Filter",
        ["All Action Bands", "Critical (16–25)", "High (10–15)", "Medium (5–9)", "Low (1–4)"],
        key="acpi_band",
    )

    if bldg_filter != "All Buildings":
        df = df[df["Building"] == bldg_filter]
    if eng_filter != "All Engineers":
        df = df[df["Responsible_Engineer"] == eng_filter]
    if band_filter != "All Action Bands":
        df = df[df["Action_Band"] == band_filter]

    if df.empty:
        st.info("No assets match the selected filters.")
        return

    # KPI Summary Cards
    crit_cnt = int((df["ACPI_Score"] >= 16).sum())
    high_cnt = int(((df["ACPI_Score"] >= 10) & (df["ACPI_Score"] <= 15)).sum())
    med_cnt = int(((df["ACPI_Score"] >= 5) & (df["ACPI_Score"] <= 9)).sum())
    low_cnt = int((df["ACPI_Score"] <= 4).sum())

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Critical (16–25)", crit_cnt, "Immediate Priority")
    k2.metric("High (10–15)", high_cnt, "Active PM Queue")
    k3.metric("Medium (5–9)", med_cnt, "Routine Maintenance")
    k4.metric("Low (1–4)", low_cnt, "Defer / Standby")

    st.divider()

    tab_sched, tab_matrix, tab_dmm = st.tabs([
        "👷 Engineer Daily Shift Scheduler",
        "🎯 5×5 ISO 55001 Risk Matrix",
        "🗂️ Engineer Responsibility Matrix (DMM) & Workload",
    ])

    # ---------------------------------------------------------
    # TAB 1: ENGINEER DAILY SHIFT SCHEDULER
    # ---------------------------------------------------------
    with tab_sched:
        scope_label = eng_filter if eng_filter != "All Engineers" else "All Engineers Combined"
        st.subheader(f"Daily Priority Work Queue — {scope_label}")
        st.caption(
            "Enter the engineer's available man-hours for today. Assets assigned to the selected engineer are ranked "
            "by ACPI_i (tie-breaking by Consequence C_i, then shorter task duration) to pack critical work into today's shift."
        )

        c_in1, c_in2 = st.columns([1.2, 1.5])
        default_hrs = 6.0 if eng_filter != "All Engineers" else 24.0
        avail_hrs_today = c_in1.number_input(
            f"Available Man-Hours Today ({scope_label})",
            min_value=0.5,
            max_value=100.0,
            value=default_hrs,
            step=0.5,
            key="eng_avail_hrs_today",
        )
        offload_warranty = c_in2.checkbox(
            "Offload Active-Warranty Assets to OEM/AMC Vendor (0.0 In-House Man-Hours)",
            value=True,
            key="acpi_offload_warranty",
        )

        # Effective in-house man-hours per task
        if offload_warranty:
            df["Effective_Man_Hrs"] = df.apply(
                lambda r: 0.0 if r["Is_Under_Warranty"] else float(r["Std_Task_Hrs"]), axis=1
            )
        else:
            df["Effective_Man_Hrs"] = df["Std_Task_Hrs"].astype(float)

        ranked_df = df.sort_values(
            by=["ACPI_Score", "Consequence_C", "Effective_Man_Hrs", "Asset_ID"],
            ascending=[False, False, True, True],
        ).reset_index(drop=True)

        ranked_df["Rank"] = ranked_df.index + 1
        ranked_df["Cum_Man_Hrs"] = ranked_df["Effective_Man_Hrs"].cumsum().round(2)

        def assign_shift_status(row: pd.Series) -> str:
            if offload_warranty and row["Is_Under_Warranty"]:
                return "🏢 Vendor Dispatch (Under Warranty)"
            if row["Cum_Man_Hrs"] <= avail_hrs_today:
                return "✅ Do Today (Within Shift)"
            return "⏳ Next Shift (Deferred)"

        ranked_df["Shift_Action"] = ranked_df.apply(assign_shift_status, axis=1)

        do_today_df = ranked_df[ranked_df["Shift_Action"] == "✅ Do Today (Within Shift)"]
        vendor_df = ranked_df[ranked_df["Shift_Action"] == "🏢 Vendor Dispatch (Under Warranty)"]
        deferred_df = ranked_df[ranked_df["Shift_Action"] == "⏳ Next Shift (Deferred)"]

        used_hrs = float(do_today_df["Effective_Man_Hrs"].sum())
        total_inhouse_demand = float(ranked_df["Effective_Man_Hrs"].sum())

        s1, s2, s3, s4 = st.columns(4)
        s1.metric("In-House Workload", f"{total_inhouse_demand:.1f} hrs", f"{len(ranked_df) - len(vendor_df)} in-house assets")
        s2.metric("Do Today (In-House)", f"{len(do_today_df)} Tasks", f"{used_hrs:.1f} / {avail_hrs_today:.1f} hrs used")
        s3.metric("Vendor-Handled", f"{len(vendor_df)} Tasks", "0.0 in-house hrs")
        s4.metric("Next Shift (Deferred)", f"{len(deferred_df)} Tasks", f"Remaining slack: {max(0.0, avail_hrs_today - used_hrs):.1f} hrs")

        display_cols = [
            "Rank",
            "Responsible_Engineer",
            "Building",
            "Asset_ID",
            "Discipline",
            "P1_1000_General_ID_Description",
            "P2_1100_Location",
            "Consequence_C",
            "Likelihood_L",
            "ACPI_Score",
            "Action_Band",
            "Warranty_Coverage",
            "Effective_Man_Hrs",
            "Cum_Man_Hrs",
            "Shift_Action",
        ]
        if "P5_5100_Spatial_Relationships" in ranked_df.columns:
            display_cols.insert(7, "P5_5100_Spatial_Relationships")

        st.dataframe(ranked_df[display_cols], use_container_width=True, hide_index=True)

    # ---------------------------------------------------------
    # TAB 2: 5x5 RISK MATRIX HEATMAP
    # ---------------------------------------------------------
    with tab_matrix:
        col_m1, col_m2 = st.columns([1.3, 1])

        with col_m1:
            counts = [[0 for _ in range(5)] for _ in range(5)]
            for _, r in df.iterrows():
                ci = max(1, min(5, int(r["Consequence_C"]))) - 1
                li = max(1, min(5, int(r["Likelihood_L"]))) - 1
                counts[ci][li] += 1

            scores = [[(c + 1) * (l + 1) for l in range(5)] for c in range(5)]
            annotations = [
                [f"ACPI: {scores[c][l]}<br>({counts[c][l]} assets)" for l in range(5)]
                for c in range(5)
            ]

            fig = px.imshow(
                scores,
                x=["L=1 (Rare)", "L=2 (Unlikely)", "L=3 (Possible)", "L=4 (Likely)", "L=5 (Almost Certain)"],
                y=["C=1 (Low)", "C=2 (Medium)", "C=3 (High)", "C=4 (Critical)", "C=5 (Catastrophic)"],
                color_continuous_scale=["#10B981", "#F59E0B", "#F97316", "#EF4444"],
                origin="lower",
                aspect="auto",
                title="5×5 ISO 55001 Risk Matrix (Live Asset Counts)",
                template="plotly_dark",
            )
            fig.update_traces(text=annotations, texttemplate="%{text}")
            fig.update_layout(
                xaxis_title="Likelihood of Failure (L)",
                yaxis_title="Consequence of Failure (C)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig, use_container_width=True)

        with col_m2:
            band_counts = df["Action_Band"].value_counts().reset_index()
            band_counts.columns = ["Action Band", "Asset Count"]
            fig_pie = px.pie(
                band_counts,
                names="Action Band",
                values="Asset Count",
                hole=0.45,
                title="Asset Distribution by ISO 55001",
                template="plotly_dark",
                color="Action Band",
                color_discrete_map={
                    "Critical (16–25)": "#EF4444",
                    "High (10–15)": "#F97316",
                    "Medium (5–9)": "#F59E0B",
                    "Low (1–4)": "#10B981",
                },
            )
            fig_pie.update_layout(paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_pie, use_container_width=True)

    # ---------------------------------------------------------
    # TAB 3: DOMAIN MAPPING MATRIX (DMM) & ENGINEER WORKLOAD
    # ---------------------------------------------------------
    with tab_dmm:
        st.subheader("Domain Mapping Matrix (DMM): Discipline → Responsible Engineer & Standard Man-Hours")
        st.caption(
            "Edit the Responsible Engineer assignments or Standard Task Man-Hours below. "
            "All assets in ADD_Backend.xlsx automatically inherit their engineer and standard task duration from this table."
        )

        # Ensure any new disciplines from uploaded Excel files appear in the DMM editor
        all_disciplines = sorted(st.session_state["add_df"]["Discipline"].dropna().astype(str).unique().tolist())
        existing_discs = set(st.session_state["engineer_dmm"]["Discipline"].tolist())
        missing_discs = [d for d in all_disciplines if d not in existing_discs]
        if missing_discs:
            extra_rows = pd.DataFrame([
                {"Discipline": d, "Responsible_Engineer": "Eng. F (General Maintenance)", "Std_Man_Hours": 2.0}
                for d in missing_discs
            ])
            st.session_state["engineer_dmm"] = pd.concat([st.session_state["engineer_dmm"], extra_rows], ignore_index=True)

        edited_dmm = st.data_editor(
            st.session_state["engineer_dmm"],
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            column_config={
                "Discipline": st.column_config.TextColumn("Asset Discipline (QCS P3)", disabled=True),
                "Responsible_Engineer": st.column_config.TextColumn("Assigned Engineer"),
                "Std_Man_Hours": st.column_config.NumberColumn(
                    "Standard PM Man-Hours / Asset", min_value=0.25, max_value=24.0, step=0.25, format="%.2f"
                ),
            },
            key="dmm_editor",
        )
        if not edited_dmm.equals(st.session_state["engineer_dmm"]):
            st.session_state["engineer_dmm"] = edited_dmm
            st.rerun()

        st.divider()
        st.subheader("Total Workload Distribution by Responsible Engineer")

        full_df = st.session_state["add_df"].copy()
        full_df["Consequence_C"] = pd.to_numeric(full_df["Consequence_C"], errors="coerce").fillna(3).astype(int)
        full_df["Likelihood_L"] = pd.to_numeric(full_df["Likelihood_L"], errors="coerce").fillna(3).astype(int)
        full_df["ACPI_Score"] = full_df["Consequence_C"] * full_df["Likelihood_L"]
        full_df["Responsible_Engineer"] = full_df["Discipline"].map(
            dict(zip(edited_dmm["Discipline"], edited_dmm["Responsible_Engineer"]))
        ).fillna("Eng. F (General Maintenance)")
        full_df["Std_Task_Hrs"] = full_df["Discipline"].map(
            dict(zip(edited_dmm["Discipline"], pd.to_numeric(edited_dmm["Std_Man_Hours"], errors="coerce").fillna(2.0)))
        ).fillna(2.0)

        eng_summary = (
            full_df.groupby("Responsible_Engineer", as_index=False)
            .agg(
                Assigned_Assets=("Asset_ID", "count"),
                Critical_High_Assets=("ACPI_Score", lambda s: int((s >= 10).sum())),
                Max_ACPI=("ACPI_Score", "max"),
                Total_Std_Man_Hours=("Std_Task_Hrs", "sum"),
            )
            .sort_values(by=["Max_ACPI", "Critical_High_Assets"], ascending=[False, False])
        )

        col_w1, col_w2 = st.columns([1.1, 1.2])
        with col_w1:
            st.dataframe(eng_summary, use_container_width=True, hide_index=True)
        with col_w2:
            fig_bar = px.bar(
                eng_summary,
                x="Responsible_Engineer",
                y="Total_Std_Man_Hours",
                color="Critical_High_Assets",
                text="Total_Std_Man_Hours",
                title="Total Assigned Man-Hours by Engineer",
                template="plotly_dark",
                color_continuous_scale="YlOrRd",
            )
            fig_bar.update_layout(
                xaxis_title="Responsible Engineer",
                yaxis_title="Total Standard Man-Hours",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_bar, use_container_width=True)