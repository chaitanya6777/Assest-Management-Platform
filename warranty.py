from datetime import date
import pandas as pd
import plotly.express as px
import streamlit as st
from app import ALLOWED_BUILDINGS, save_backend_excel


def compute_effective_expiry(row: pd.Series):
    """Computes T_exp,i = max(T_DLP_exp,i, T_inst,i + Delta_T_OEM,i, T_AMC_exp,i)."""
    candidates = []

    inst_raw = row.get("Install_Date")
    warr_months = row.get("OEM_Warranty_Months")
    if pd.notna(inst_raw) and str(inst_raw).strip() not in ("", "None", "nan", "NaT"):
        try:
            months = int(float(warr_months)) if pd.notna(warr_months) else 0
            oem_exp = (pd.Timestamp(inst_raw) + pd.DateOffset(months=months)).date()
            candidates.append(("OEM Warranty", oem_exp))
        except Exception:
            pass

    dlp_raw = row.get("DLP_Expiry_Date")
    if pd.notna(dlp_raw) and str(dlp_raw).strip() not in ("", "None", "nan", "NaT"):
        try:
            candidates.append(("EPC DLP", pd.Timestamp(dlp_raw).date()))
        except Exception:
            pass

    amc_raw = row.get("AMC_Expiry_Date")
    if pd.notna(amc_raw) and str(amc_raw).strip() not in ("", "None", "nan", "NaT"):
        try:
            candidates.append(("Service AMC", pd.Timestamp(amc_raw).date()))
        except Exception:
            pass

    if not candidates:
        return None, "No Coverage Recorded"

    best_layer, best_date = max(candidates, key=lambda item: item[1])
    return best_date, best_layer


def render():
    st.markdown(
        """
        <div class="hero-banner">
            <h2>🛡️ Framework 3: Asset Warranty Status Tracker</h2>
            <p>Evaluates EPC DLP, OEM Warranty, and Service AMC dates across Buildings A01 & D03</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.latex(
        r"T_{\text{exp}, i} = \max\Big(T_{\text{DLP\_exp}, i},\; T_{\text{inst}, i} + \Delta T_{\text{OEM}, i},\; T_{\text{AMC\_exp}, i}\Big)"
        r"\quad \Longrightarrow \quad \Delta R_i(t) = T_{\text{exp}, i} - t"
    )

    df = st.session_state["add_df"].copy()
    if df.empty:
        st.warning("No assets found in `ADD_Backend.xlsx`. Please add assets or upload an Excel sheet on the Home page first.")
        return

    # Filters
    f1, f2, f3, f4 = st.columns(4)
    ref_date = f1.date_input("Reference Date (t)", value=date.today())
    bldg_filter = f2.selectbox("Building-Wise Filter", ["All Buildings"] + ALLOWED_BUILDINGS, key="warr_bldg")
    disc_filter = f3.selectbox(
        "Discipline Filter",
        ["All Disciplines"] + sorted(df["Discipline"].dropna().astype(str).unique().tolist()),
        key="warr_disc",
    )
    status_filter = f4.selectbox(
        "Warranty Status Filter",
        ["All Assets", "Under Warranty (Active)", "Out of Warranty (Expired)"],
        key="warr_status_filter",
    )

    if bldg_filter != "All Buildings" and "Building" in df.columns:
        df = df[df["Building"] == bldg_filter]
    if disc_filter != "All Disciplines" and "Discipline" in df.columns:
        df = df[df["Discipline"] == disc_filter]

    if df.empty:
        st.info("No assets match the selected filters.")
        return

    # Evaluate Effective Expiry & Active vs. Expired Status
    exp_dates = []
    active_layers = []
    rem_days_list = []
    status_clean = []
    status_display = []

    for _, row in df.iterrows():
        eff_dt, layer = compute_effective_expiry(row)
        exp_dates.append(str(eff_dt) if eff_dt else "N/A")
        active_layers.append(layer)

        if eff_dt is None:
            rem_days = None
            is_active = False
        else:
            rem_days = (eff_dt - ref_date).days
            is_active = rem_days > 0

        rem_days_list.append(rem_days)

        if is_active:
            status_clean.append("Under Warranty (Active)")
            status_display.append("✅ Under Warranty (Active)")
        else:
            status_clean.append("Out of Warranty (Expired)")
            status_display.append("❌ Out of Warranty (Expired)")

    df["Effective_Expiry"] = exp_dates
    df["Governing_Layer"] = active_layers
    df["Remaining_Days"] = rem_days_list
    df["Status_Category"] = status_clean
    df["Warranty_Status"] = status_display

    if status_filter != "All Assets":
        df = df[df["Status_Category"] == status_filter]

    if df.empty:
        st.info(f"No assets found under '{status_filter}'.")
        return

    # KPI Summary
    total_cnt = len(df)
    active_cnt = int((df["Status_Category"] == "Under Warranty (Active)").sum())
    expired_cnt = int((df["Status_Category"] == "Out of Warranty (Expired)").sum())
    expiring_30d_cnt = sum(1 for r in df["Remaining_Days"] if r is not None and 0 < r <= 30)

    active_pct = (active_cnt / total_cnt * 100.0) if total_cnt > 0 else 0.0
    expired_pct = (expired_cnt / total_cnt * 100.0) if total_cnt > 0 else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Assets Evaluated", f"{total_cnt}")
    k2.metric("Under Warranty (Active)", f"{active_cnt}", f"{active_pct:.1f}% of evaluated")
    k3.metric("Out of Warranty (Expired)", f"{expired_cnt}", f"{expired_pct:.1f}% of evaluated")
    k4.metric("Expiring Within 30 Days", f"{expiring_30d_cnt}", "0 < ΔR ≤ 30 days")

    st.divider()

    # Main Warranty Status Table
    st.subheader("Asset Warranty Status Table")
    desired_cols = [
        "Building",
        "Asset_ID",
        "Discipline",
        "P1_1000_General_ID_Description",
        "Install_Date",
        "OEM_Warranty_Months",
        "Effective_Expiry",
        "Governing_Layer",
        "Remaining_Days",
        "Warranty_Status",
    ]
    show_cols = [c for c in desired_cols if c in df.columns]
    st.dataframe(df[show_cols], use_container_width=True, hide_index=True)

    # Chart + Warranty Coverage Updater
    c_left, c_right = st.columns([1.2, 1])

    with c_left:
        chart_df = (
            df.groupby(["Building", "Status_Category"])
            .size()
            .reset_index(name="Asset Count")
        )
        fig_warr = px.bar(
            chart_df,
            x="Building",
            y="Asset Count",
            color="Status_Category",
            barmode="group",
            text_auto=True,
            title="Under Warranty (Active) vs. Out of Warranty (Expired) by Building",
            template="plotly_dark",
            color_discrete_map={
                "Under Warranty (Active)": "#10B981",
                "Out of Warranty (Expired)": "#EF4444",
            },
        )
        fig_warr.update_layout(
            legend_title="Warranty Status",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(19,26,42,0.65)",
        )
        st.plotly_chart(fig_warr, use_container_width=True)

    with c_right:
        st.subheader("📅 Update Asset Warranty Coverage")
        st.caption("Updates installation, OEM warranty, DLP, or AMC expiry dates")
        full_df = st.session_state["add_df"]
        asset_list = full_df["Asset_ID"].dropna().astype(str).tolist() if "Asset_ID" in full_df.columns else []

        if asset_list:
            with st.form("warranty_update_form"):
                sel_asset = st.selectbox("Select Asset ID", asset_list)
                u_inst = st.date_input("Installation Date", value=date.today())
                u_months = st.number_input("OEM Warranty Duration (Months)", min_value=0, max_value=240, value=12, step=6)

                u_has_dlp = st.checkbox("Set / Update EPC DLP Expiry Date", value=False)
                u_dlp = st.date_input("DLP Expiry Date", value=date.today()) if u_has_dlp else None

                u_has_amc = st.checkbox("Set / Update Service AMC Expiry Date", value=False)
                u_amc = st.date_input("AMC Expiry Date", value=date.today()) if u_has_amc else None

                if st.form_submit_button("💾 Save Warranty Dates"):
                    idx = full_df[full_df["Asset_ID"].astype(str) == sel_asset].index
                    if "Install_Date" in full_df.columns:
                        full_df.loc[idx, "Install_Date"] = str(u_inst)
                    if "OEM_Warranty_Months" in full_df.columns:
                        full_df.loc[idx, "OEM_Warranty_Months"] = int(u_months)
                    if "DLP_Expiry_Date" in full_df.columns:
                        full_df.loc[idx, "DLP_Expiry_Date"] = str(u_dlp) if u_dlp else None
                    if "AMC_Expiry_Date" in full_df.columns:
                        full_df.loc[idx, "AMC_Expiry_Date"] = str(u_amc) if u_amc else None

                    if "P10_2300_Warranties" in full_df.columns:
                        oem_exp_dt = (pd.Timestamp(u_inst) + pd.DateOffset(months=int(u_months))).date()
                        cands = [oem_exp_dt] + ([u_dlp] if u_dlp else []) + ([u_amc] if u_amc else [])
                        eff_dt = max(cands)
                        full_df.loc[idx, "P10_2300_Warranties"] = (
                            f"Inst: {u_inst} | OEM: {int(u_months)}m | Eff Exp: {eff_dt}"
                        )

                    st.session_state["add_df"] = full_df
                    save_backend_excel(full_df)
                    st.success(f"Updated warranty coverage for `{sel_asset}` in `ADD_Backend.xlsx`.")
                    st.rerun()