from datetime import date
import io
import pandas as pd
import streamlit as st
from app import (
    ALLOWED_BUILDINGS,
    create_empty_backend_df,
    normalize_and_enrich_df,
    save_backend_excel,
)


def build_excel_template_bytes() -> bytes:
    """Generates a clean blank Excel template (.xlsx) with P1–P17 columns for Buildings A01 & D03."""
    template_df = create_empty_backend_df()
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        template_df.to_excel(writer, sheet_name="ADD_Master", index=False)
        ws = writer.sheets["ADD_Master"]
        for col_cells in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col_cells)
            ws.column_dimensions[col_cells[0].column_letter].width = max(max_len + 4, 18)
    return buffer.getvalue()


def render():
    st.markdown(
        """
        <div class="hero-banner">
            <h2>🏢 Integrated Asset Data Dictionary (ADD) — Buildings A01 & D03</h2>
            <p>Live Asset Repository</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    df = st.session_state["add_df"]

    total_assets = len(df)
    a01_assets = int((df["Building"] == "A01").sum()) if total_assets > 0 else 0
    d03_assets = int((df["Building"] == "D03").sum()) if total_assets > 0 else 0
    total_capex = float(pd.to_numeric(df["Replacement_Cost_INR"], errors="coerce").fillna(0).sum()) if total_assets > 0 else 0.0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Registered Assets", f"{total_assets}")
    c2.metric("Building A01 Assets", f"{a01_assets}")
    c3.metric("Building D03 Assets", f"{d03_assets}")
    #c4.metric("Total Replacement Value", f"₹{total_capex:,.0f}")

    st.divider()

    tab_view, tab_form, tab_upload = st.tabs([
        "📋 Live ADD Editor",
        "➕ Add Asset",
        "📤 Upload / Download ADD Excel Sheet",
    ])

    # ---------------------------------------------------------
    # TAB 1: VIEW, FILTER, INLINE-EDIT & SAVE TO ADD_Backend.xlsx
    # ---------------------------------------------------------
    with tab_view:
        if df.empty:
            st.info(
                "`ADD_Backend.xlsx` currently has **0 rows**. "
                "Use the **Add Asset (P1–P17 Dashboard Form)** tab or **Upload ADD Excel Sheet** tab to populate assets for **Building A01** and **Building D03**."
            )
        else:
            f1, f2, f3 = st.columns([1, 1, 2])
            sel_bldg = f1.selectbox("Filter by Building", ["All Buildings"] + ALLOWED_BUILDINGS, key="home_bldg_filter")

            disc_opts = ["All Disciplines"] + sorted(df["Discipline"].dropna().astype(str).unique().tolist())
            sel_disc = f2.selectbox("Filter by Discipline", disc_opts, key="home_disc_filter")

            search_txt = f3.text_input("Search Asset ID, Description, Location, or OEM", "", key="home_search")

            filtered = df.copy()
            if sel_bldg != "All Buildings":
                filtered = filtered[filtered["Building"] == sel_bldg]
            if sel_disc != "All Disciplines":
                filtered = filtered[filtered["Discipline"] == sel_disc]
            if search_txt.strip():
                mask = filtered.apply(lambda r: r.astype(str).str.contains(search_txt, case=False).any(), axis=1)
                filtered = filtered[mask]

            st.caption("Edit any cell directly in the table below and click **Save Table Edits to data.xlsx**.")
            edited_subset = st.data_editor(
                filtered,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Building": st.column_config.SelectboxColumn("Building", options=ALLOWED_BUILDINGS, required=True),
                    "Condition_Index_QCS": st.column_config.NumberColumn("QCS Condition (1-5)", min_value=1, max_value=5, step=1),
                    "Consequence_C": st.column_config.NumberColumn("Consequence C (1-5)", min_value=1, max_value=5, step=1),
                    "Likelihood_L": st.column_config.NumberColumn("Likelihood L (1-5)", min_value=1, max_value=5, step=1),
                },
                key="home_data_editor",
            )

            col_save, col_dl, col_del = st.columns([1.5, 1.5, 2.0])

            with col_save:
                if st.button("💾 Save Table Edits", type="primary", use_container_width=True):
                    full_df = st.session_state["add_df"].copy()
                    full_df.update(edited_subset)
                    full_df = normalize_and_enrich_df(full_df)
                    st.session_state["add_df"] = full_df
                    save_backend_excel(full_df)
                    st.success("All inline edits saved to `ADD_Backend.xlsx`!")
                    st.rerun()

            with col_dl:
                out_buf = io.BytesIO()
                with pd.ExcelWriter(out_buf, engine="openpyxl") as writer:
                    filtered.to_excel(writer, sheet_name="ADD_Master", index=False)
                st.download_button(
                    label="⬇️ Export View to Excel (.xlsx)",
                    data=out_buf.getvalue(),
                    file_name="ADD_Backend_Export.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )

            with col_del:
                with st.expander("🗑️ Delete an Asset Record"):
                    asset_ids = df["Asset_ID"].dropna().astype(str).tolist()
                    if asset_ids:
                        del_id = st.selectbox("Select Asset ID to Remove", asset_ids)
                        if st.button("Confirm Delete", type="secondary"):
                            updated_df = df[df["Asset_ID"].astype(str) != del_id].reset_index(drop=True)
                            st.session_state["add_df"] = updated_df
                            save_backend_excel(updated_df)
                            st.success(f"Deleted `{del_id}` from `ADD_Backend.xlsx`.")
                            st.rerun()

    # ---------------------------------------------------------
    # TAB 2: ADD NEW ASSET (P1 TO P17 FORM -> WRITES TO EXCEL)
    # ---------------------------------------------------------
    with tab_form:
        st.subheader("Enter Asset Parameters")
        st.caption("Leave unverified fields blank — Framework 1 (DCS) will automatically evaluate populated vs. missing parameters.")

        with st.form("p1_p17_entry_form", clear_on_submit=True):
            # --- TIER 1 ---
            st.markdown("#### Tier 1: Core & Spatial Data")
            t1_c1, t1_c2, t1_c3 = st.columns(3)
            building = t1_c1.selectbox("Building Block * (2 Buildings Only)", ALLOWED_BUILDINGS)
            asset_id = t1_c2.text_input("Asset ID *", placeholder="e.g., A01-AC-01")
            asset_desc = t1_c3.text_input("P1 [1000] Description *", placeholder="e.g., 2.0 TR Inverter Split AC")

            t1_c4, t1_c5, t1_c6 = st.columns(3)
            floor_room = t1_c4.text_input("P2 [1100] Floor & Room Location", placeholder="e.g., GF | A01-GF-102 Server Room")
            discipline = t1_c5.selectbox(
                "Discipline Category",
                ["HVAC", "Electrical", "IT Hardware", "Furniture", "Civil & Architectural", "Fire & Safety", "Plumbing / Hydraulic"],
            )
            uniclass_code = t1_c6.text_input("P3 [1200] Uniclass 2015 Code", placeholder="e.g., Pr_65_67_04")

            t1_c7, t1_c8, t1_c9 = st.columns(3)
            space_use = t1_c7.text_input("P4 [5000] Space Use & Area (m²)", placeholder="e.g., Server Room, 40 m²")
            space_std = t1_c8.selectbox("QCS Table 7 Space Standard", ["S5", "S4", "S3", "S2", "S1"], index=1)
            spatial_rel = t1_c9.text_input("P5 [5100] Spatial / Feeder Relationship", placeholder="e.g., Fed by A01-EL-01 | Zone: Core")

            t1_c10, t1_c11 = st.columns(2)
            env_req = t1_c10.text_input("P6 [5200] Environmental Requirement", placeholder="e.g., 24x7 Precision Cooling")
            redundancy = t1_c11.selectbox("Standby Redundancy Level", ["N+0", "N+1", "Shared", "N/A"])

            st.divider()

            # --- TIER 2 ---
            st.markdown("#### Tier 2: Product & Technical Specification Data")
            t2_c1, t2_c2, t2_c3 = st.columns(3)
            oem_supply = t2_c1.text_input("P7 [2000] OEM Brand, Model & Serial No.", placeholder="e.g., Daikin FTKM60 | SN: DK9821")
            tech_specs = t2_c2.text_input("P8 [2100] Technical Specifications", placeholder="e.g., 2.0 TR, 230V 1-Ph, R32")
            geometry_info = t2_c3.text_input("P9 [2200] Geometry (GUID / LOD / Pin XY)", placeholder="e.g., GUID-A01-04 | LOD 300 | Grade X")

            t2_c4, t2_c5, t2_c6, t2_c7 = st.columns(4)
            install_dt = t2_c4.date_input("P10 [2300] Installation Date", value=date.today())
            oem_warr_months = t2_c5.number_input("OEM Warranty (Months)", min_value=0, max_value=240, value=12, step=6)
            has_dlp = t2_c6.checkbox("Has EPC DLP Expiry?", value=False)
            dlp_dt = t2_c6.date_input("DLP Expiry Date", value=date.today()) if has_dlp else None
            has_amc = t2_c7.checkbox("Has AMC Expiry?", value=False)
            amc_dt = t2_c7.date_input("AMC Expiry Date", value=date.today()) if has_amc else None

            ext_ref_url = st.text_input("P11 [2400] External Reference URL (Datasheet / Spec PDF)", placeholder="https://...")

            st.divider()

            # --- TIER 3 ---
            st.markdown("#### Tier 3: Basic O&M & Extended Lifecycle Data")
            t3_c1, t3_c2, t3_c3 = st.columns(3)
            compliance_status = t3_c1.text_input("P12 [3000] Certification / Compliance (Y/N)", placeholder="e.g., Y | CEIG & Safety Certified")
            pm_interval = t3_c2.selectbox("P13 [3100] PM Schedule Interval", ["Monthly", "Quarterly", "Bi-Annual", "Annual", "Condition-Based"])
            tech_hrs = t3_c3.number_input("Required Technician Hours (Tech_Hrs)", min_value=0.5, max_value=40.0, value=3.0, step=0.5)

            t3_c4, t3_c5, t3_c6 = st.columns(3)
            om_manual_url = t3_c4.text_input("P14 [3200] O&M Manual / Log URL", placeholder="https://...")
            cond_choice = t3_c5.selectbox(
                "P15 [4000] QCS Condition Index (1–5)",
                [
                    "5 - Excellent (ISO Gr 1 -> L=1)",
                    "4 - Good (ISO Gr 2 -> L=2)",
                    "3 - Fair (ISO Gr 3 -> L=3)",
                    "2 - Poor (ISO Gr 4 -> L=4)",
                    "1 - Very Poor (ISO Gr 5 -> L=5)",
                ],
                index=1,
            )
            consequence_c = t3_c6.selectbox(
                "P16 [4100] Consequence of Failure (C_i: 1–5)",
                [
                    "1 - Low (<₹10K / S1-S2 / N+1)",
                    "2 - Medium (<4 hrs / S3 / Shared)",
                    "3 - High (4-24 hrs / S4 / Single Unit)",
                    "4 - Critical (1-7 days / S5 / N+0)",
                    "5 - Catastrophic (>7 days / Block Root)",
                ],
                index=2,
            )

            t3_c7, t3_c8, t3_c9 = st.columns(3)
            replace_cost = t3_c7.number_input("P17 [4200] Replacement Cost (₹ INR)", min_value=0.0, value=50000.0, step=1000.0)
            repair_quote = t3_c8.number_input("Quoted Repair Cost (₹ INR)", min_value=0.0, value=0.0, step=500.0)
            ticket_active = t3_c9.selectbox("Active Malfunction Ticket? (Framework 3)", ["No", "Yes"])

            t3_c10, t3_c11 = st.columns(2)
            fault_desc = t3_c10.text_input("Reported Fault Description (if any)", placeholder="e.g., Compressor fault / PCB failure")
            fault_covered = t3_c11.selectbox("Fault in Warranty/DLP/AMC Scope?", ["Yes", "No"])

            submitted = st.form_submit_button("💾 Save Asset", use_container_width=True)

            if submitted:
                if not asset_id.strip():
                    st.error("Asset ID is required to create a unique record.")
                else:
                    qcs_cond_num = int(cond_choice.split("-")[0].strip())
                    l_val = 6 - qcs_cond_num
                    c_val = int(consequence_c.split("-")[0].strip())
                    acpi_val = c_val * l_val

                    oem_exp_dt = (pd.Timestamp(install_dt) + pd.DateOffset(months=int(oem_warr_months))).date()
                    candidate_dates = [oem_exp_dt]
                    if dlp_dt:
                        candidate_dates.append(dlp_dt)
                    if amc_dt:
                        candidate_dates.append(amc_dt)
                    eff_exp_dt = max(candidate_dates)

                    p1_val = f"{asset_id.strip()}: {asset_desc.strip()}" if asset_desc.strip() else asset_id.strip()
                    p2_val = f"{building} | {floor_room.strip()}" if floor_room.strip() else ""
                    p3_val = f"{discipline} | {uniclass_code.strip()}" if uniclass_code.strip() else discipline
                    p4_val = f"{space_use.strip()} | {space_std}" if space_use.strip() else ""
                    p6_val = f"{env_req.strip()} | {redundancy}" if env_req.strip() else ""
                    p10_val = f"Inst: {install_dt} | OEM: {oem_warr_months}m | Eff Exp: {eff_exp_dt}"
                    p13_val = f"{pm_interval} PM | {tech_hrs:.1f} hrs"
                    p15_val = f"QCS Index {qcs_cond_num} (L={l_val})"
                    p16_val = f"C={c_val}, L={l_val}, ACPI={acpi_val}"
                    p17_val = f"Replace: ₹{replace_cost:,.0f} | Repair Quote: ₹{repair_quote:,.0f}" if replace_cost > 0 or repair_quote > 0 else ""

                    new_row = {
                        "Building": building,
                        "Asset_ID": asset_id.strip(),
                        "Discipline": discipline,
                        "P1_1000_General_ID_Description": p1_val,
                        "P2_1100_Location": p2_val,
                        "P3_1200_Classification_Category": p3_val,
                        "P4_5000_Space_Characteristics": p4_val,
                        "P5_5100_Spatial_Relationships": spatial_rel.strip() or None,
                        "P6_5200_Space_Requirements": p6_val or None,
                        "P7_2000_Manufacture_Supply": oem_supply.strip() or None,
                        "P8_2100_Specifications": tech_specs.strip() or None,
                        "P9_2200_Geometry": geometry_info.strip() or None,
                        "P10_2300_Warranties": p10_val,
                        "P11_2400_External_References": ext_ref_url.strip() or None,
                        "P12_3000_Certification_Compliance": compliance_status.strip() or None,
                        "P13_3100_Lifecycle_Maintenance": p13_val,
                        "P14_3200_OM_External_References": om_manual_url.strip() or None,
                        "P15_4000_Condition": p15_val,
                        "P16_4100_Risk": p16_val,
                        "P17_4200_Financial": p17_val or None,
                        "Space_Standard": space_std,
                        "Redundancy": redundancy,
                        "Install_Date": str(install_dt),
                        "OEM_Warranty_Months": int(oem_warr_months),
                        "DLP_Expiry_Date": str(dlp_dt) if dlp_dt else None,
                        "AMC_Expiry_Date": str(amc_dt) if amc_dt else None,
                        "Tech_Hrs": float(tech_hrs),
                        "Condition_Index_QCS": qcs_cond_num,
                        "Consequence_C": c_val,
                        "Likelihood_L": l_val,
                        "ACPI_Score": acpi_val,
                        "Replacement_Cost_INR": float(replace_cost),
                        "Quoted_Repair_Cost_INR": float(repair_quote),
                        "Malfunction_Ticket_Active": ticket_active,
                        "Fault_Description": fault_desc.strip() or None,
                        "Fault_In_Covered_Scope": fault_covered,
                    }

                    updated_df = pd.concat([st.session_state["add_df"], pd.DataFrame([new_row])], ignore_index=True)
                    st.session_state["add_df"] = updated_df
                    save_backend_excel(updated_df)
                    st.success(f"Asset `{asset_id.strip()}` saved permanently to `ADD_Backend.xlsx`!")
                    st.rerun()

    # ---------------------------------------------------------
    # TAB 3: UPLOAD EXCEL SHEET OR DOWNLOAD BLANK TEMPLATE
    # ---------------------------------------------------------
    with tab_upload:
        st.subheader("Import Excel Sheet")
        st.markdown(
            "Upload an Excel sheet "
            "or download a blank template below."
        )

        st.download_button(
            label="📥 Download Blank ADD Excel Template)",
            data=build_excel_template_bytes(),
            file_name="ADD_P1_P17_Template.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        st.divider()
        upload_mode = st.radio(
            "Import Mode",
            ["Append rows to existing data.xlsx", "Replace entire data.xlsx with uploaded file"],
            horizontal=True,
        )
        uploaded_file = st.file_uploader("Upload Excel File (.xlsx)", type=["xlsx"])

        if uploaded_file is not None:
            try:
                raw_uploaded = pd.read_excel(uploaded_file)
                normalized_df = normalize_and_enrich_df(raw_uploaded)
                st.write(f"Preview of **{len(normalized_df)}** parsed rows:")
                st.dataframe(normalized_df.head(10), use_container_width=True, hide_index=True)

                if st.button("✅ Commit Uploaded Data to ADD_Backend.xlsx", type="primary"):
                    if upload_mode.startswith("Append"):
                        final_df = pd.concat([st.session_state["add_df"], normalized_df], ignore_index=True)
                    else:
                        final_df = normalized_df.reset_index(drop=True)

                    st.session_state["add_df"] = final_df
                    save_backend_excel(final_df)
                    st.success(f"Saved {len(final_df)} total assets to `ADD_Backend.xlsx`!")
                    st.rerun()
            except Exception as exc:
                st.error(f"Failed to parse uploaded Excel file: {exc}")