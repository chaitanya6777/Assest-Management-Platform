import os
import re
import sys
import pandas as pd
import streamlit as st

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

# Locate existing ADD_Backend.xlsx in Dashboard/ first, then parent directory
LOCAL_BACKEND_PATH = os.path.join(CURRENT_DIR, "ADD_Backend.xlsx")
PARENT_BACKEND_PATH = os.path.join(os.path.dirname(CURRENT_DIR), "ADD_Backend.xlsx")

ALLOWED_BUILDINGS = ["A01", "D03"]

QCS_17_COLUMNS = [
    "P1_1000_General_ID_Description",
    "P2_1100_Location",
    "P3_1200_Classification_Category",
    "P4_5000_Space_Characteristics",
    "P5_5100_Spatial_Relationships",
    "P6_5200_Space_Requirements",
    "P7_2000_Manufacture_Supply",
    "P8_2100_Specifications",
    "P9_2200_Geometry",
    "P10_2300_Warranties",
    "P11_2400_External_References",
    "P12_3000_Certification_Compliance",
    "P13_3100_Lifecycle_Maintenance",
    "P14_3200_OM_External_References",
    "P15_4000_Condition",
    "P16_4100_Risk",
    "P17_4200_Financial",
]

HELPER_COLUMNS = [
    "Building",
    "Asset_ID",
    "Discipline",
    "Space_Standard",
    "Redundancy",
    "Install_Date",
    "OEM_Warranty_Months",
    "DLP_Expiry_Date",
    "AMC_Expiry_Date",
    "Tech_Hrs",
    "Condition_Index_QCS",
    "Consequence_C",
    "Likelihood_L",
    "ACPI_Score",
    "Replacement_Cost_INR",
    "Quoted_Repair_Cost_INR",
    "Malfunction_Ticket_Active",
    "Fault_Description",
    "Fault_In_Covered_Scope",
]

ALL_BACKEND_COLUMNS = ["Building", "Asset_ID", "Discipline"] + QCS_17_COLUMNS + [
    c for c in HELPER_COLUMNS if c not in ("Building", "Asset_ID", "Discipline")
]


def resolve_backend_path() -> str:
    """Finds the active ADD_Backend.xlsx path without overwriting an existing file."""
    if os.path.exists(LOCAL_BACKEND_PATH):
        return LOCAL_BACKEND_PATH
    if os.path.exists(PARENT_BACKEND_PATH):
        return PARENT_BACKEND_PATH
    return LOCAL_BACKEND_PATH


def create_empty_backend_df() -> pd.DataFrame:
    return pd.DataFrame(columns=ALL_BACKEND_COLUMNS)


def save_backend_excel(df: pd.DataFrame) -> str:
    """Persists the DataFrame back to ADD_Backend.xlsx while preserving sheet integrity."""
    target_path = resolve_backend_path()
    out_df = df.copy()
    for col in ALL_BACKEND_COLUMNS:
        if col not in out_df.columns:
            out_df[col] = None
    extra_cols = [c for c in out_df.columns if c not in ALL_BACKEND_COLUMNS]
    out_df = out_df[ALL_BACKEND_COLUMNS + extra_cols]

    sheet_name = "ADD_Master"
    if os.path.exists(target_path):
        try:
            xl = pd.ExcelFile(target_path)
            if xl.sheet_names:
                sheet_name = xl.sheet_names[0]
        except Exception:
            pass

    with pd.ExcelWriter(target_path, engine="openpyxl") as writer:
        out_df.to_excel(writer, sheet_name=sheet_name, index=False)
    return target_path


def normalize_and_enrich_df(raw_df: pd.DataFrame) -> pd.DataFrame:
    """
    Maps columns from ADD_Backend.xlsx (whether named P1..P17, QCS codes 1000..5200, or full headers)
    into the canonical schema and extracts numeric/date fields for Frameworks 1, 2, and 3.
    """
    df = raw_df.copy()
    col_map = {}

    p_patterns = {
        r"^p1(\b|_|\s|\()|^1000(\b|_|\s)": "P1_1000_General_ID_Description",
        r"^p2(\b|_|\s|\()|^1100(\b|_|\s)": "P2_1100_Location",
        r"^p3(\b|_|\s|\()|^1200(\b|_|\s)": "P3_1200_Classification_Category",
        r"^p4(\b|_|\s|\()|^5000(\b|_|\s)": "P4_5000_Space_Characteristics",
        r"^p5(\b|_|\s|\()|^5100(\b|_|\s)": "P5_5100_Spatial_Relationships",
        r"^p6(\b|_|\s|\()|^5200(\b|_|\s)": "P6_5200_Space_Requirements",
        r"^p7(\b|_|\s|\()|^2000(\b|_|\s)": "P7_2000_Manufacture_Supply",
        r"^p8(\b|_|\s|\()|^2100(\b|_|\s)": "P8_2100_Specifications",
        r"^p9(\b|_|\s|\()|^2200(\b|_|\s)": "P9_2200_Geometry",
        r"^p10(\b|_|\s|\()|^2300(\b|_|\s)": "P10_2300_Warranties",
        r"^p11(\b|_|\s|\()|^2400(\b|_|\s)": "P11_2400_External_References",
        r"^p12(\b|_|\s|\()|^3000(\b|_|\s)": "P12_3000_Certification_Compliance",
        r"^p13(\b|_|\s|\()|^3100(\b|_|\s)": "P13_3100_Lifecycle_Maintenance",
        r"^p14(\b|_|\s|\()|^3200(\b|_|\s)": "P14_3200_OM_External_References",
        r"^p15(\b|_|\s|\()|^4000(\b|_|\s)": "P15_4000_Condition",
        r"^p16(\b|_|\s|\()|^4100(\b|_|\s)": "P16_4100_Risk",
        r"^p17(\b|_|\s|\()|^4200(\b|_|\s)": "P17_4200_Financial",
    }

    for orig_col in df.columns:
        low = str(orig_col).strip().lower()
        for pat, target in p_patterns.items():
            if re.search(pat, low) and target not in col_map.values():
                col_map[orig_col] = target
                break

    df = df.rename(columns=col_map)

    for col in ALL_BACKEND_COLUMNS:
        if col not in df.columns:
            df[col] = None

    for idx, row in df.iterrows():
        p1_str = str(row.get("P1_1000_General_ID_Description") or "")
        p2_str = str(row.get("P2_1100_Location") or "")
        p3_str = str(row.get("P3_1200_Classification_Category") or "")
        p10_str = str(row.get("P10_2300_Warranties") or "")
        p13_str = str(row.get("P13_3100_Lifecycle_Maintenance") or "")
        p15_str = str(row.get("P15_4000_Condition") or "")
        p16_str = str(row.get("P16_4100_Risk") or "")
        p17_str = str(row.get("P17_4200_Financial") or "")

        if pd.isna(row["Asset_ID"]) or str(row["Asset_ID"]).strip() in ("", "None", "nan"):
            df.at[idx, "Asset_ID"] = p1_str.split(":")[0].strip() if p1_str.strip() else f"ASSET-{idx + 1:03d}"

        # Enforce strictly 2 buildings: A01 or D03
        raw_bldg = str(row.get("Building") or "").strip().upper()
        if raw_bldg not in ALLOWED_BUILDINGS:
            combined = f"{p1_str} {p2_str}".upper()
            df.at[idx, "Building"] = "D03" if "D03" in combined else "A01"
        else:
            df.at[idx, "Building"] = raw_bldg

        if pd.isna(row["Discipline"]) or str(row["Discipline"]).strip() in ("", "None", "nan"):
            df.at[idx, "Discipline"] = p3_str.split("|")[0].strip() if p3_str.strip() else "General"

        # Parse Install_Date & OEM_Warranty_Months from P10 if not explicitly populated
        if pd.isna(row["Install_Date"]) or str(row["Install_Date"]).strip() in ("", "None", "nan"):
            m_dt = re.search(r"(\d{4}-\d{2}-\d{2})", p10_str)
            if m_dt:
                df.at[idx, "Install_Date"] = m_dt.group(1)

        if pd.isna(row["OEM_Warranty_Months"]):
            m_wm = re.search(r"(\d+)\s*m", p10_str.lower())
            df.at[idx, "OEM_Warranty_Months"] = int(m_wm.group(1)) if m_wm else 12

        # Parse Tech_Hrs from P13 if missing
        if pd.isna(row["Tech_Hrs"]):
            m_hrs = re.search(r"(\d+(?:\.\d+)?)\s*h", p13_str.lower())
            df.at[idx, "Tech_Hrs"] = float(m_hrs.group(1)) if m_hrs else 2.0

        # Parse Condition Index (QCS 1-5) & Likelihood L (1-5)
        if pd.isna(row["Condition_Index_QCS"]):
            m_cond = re.search(r"\b([1-5])\b", p15_str)
            df.at[idx, "Condition_Index_QCS"] = int(m_cond.group(1)) if m_cond else 3

        if pd.isna(row["Likelihood_L"]):
            cond_val = int(df.at[idx, "Condition_Index_QCS"])
            df.at[idx, "Likelihood_L"] = max(1, min(5, 6 - cond_val))

        # Parse Consequence C (1-5) & ACPI = C x L
        if pd.isna(row["Consequence_C"]):
            m_c = re.search(r"c\s*=?\s*([1-5])", p16_str.lower())
            df.at[idx, "Consequence_C"] = int(m_c.group(1)) if m_c else 3

        df.at[idx, "ACPI_Score"] = int(df.at[idx, "Consequence_C"]) * int(df.at[idx, "Likelihood_L"])

        # Parse Financial Costs from P17 if missing
        nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", p17_str)]
        if pd.isna(row["Replacement_Cost_INR"]):
            df.at[idx, "Replacement_Cost_INR"] = nums[0] if len(nums) >= 1 else 0.0
        if pd.isna(row["Quoted_Repair_Cost_INR"]):
            df.at[idx, "Quoted_Repair_Cost_INR"] = nums[1] if len(nums) >= 2 else 0.0

        if pd.isna(row["Malfunction_Ticket_Active"]) or str(row["Malfunction_Ticket_Active"]).strip() in ("", "None", "nan"):
            df.at[idx, "Malfunction_Ticket_Active"] = "Yes" if float(df.at[idx, "Quoted_Repair_Cost_INR"] or 0) > 0 else "No"

        if pd.isna(row["Fault_In_Covered_Scope"]) or str(row["Fault_In_Covered_Scope"]).strip() in ("", "None", "nan"):
            df.at[idx, "Fault_In_Covered_Scope"] = "Yes"

    extra_cols = [c for c in df.columns if c not in ALL_BACKEND_COLUMNS]
    return df[ALL_BACKEND_COLUMNS + extra_cols]


def load_backend_excel() -> pd.DataFrame:
    """Reads existing ADD_Backend.xlsx safely without overwriting user data."""
    backend_path = resolve_backend_path()
    if os.path.exists(backend_path):
        try:
            raw_df = pd.read_excel(backend_path)
            return normalize_and_enrich_df(raw_df)
        except Exception as exc:
            st.error(f"Error reading `{backend_path}`: {exc}")
            return create_empty_backend_df()
    df = create_empty_backend_df()
    save_backend_excel(df)
    return df


def inject_dark_theme_css():
    """Applies custom glassmorphic dark-mode styling across all Streamlit components."""
    st.markdown(
        """
        <style>
        .stApp {
            background: radial-gradient(circle at top right, #131C31 0%, #0B0F19 55%);
            color: #F1F5F9;
        }
        section[data-testid="stSidebar"] {
            background-color: #0E1424;
            border-right: 1px solid rgba(56, 189, 248, 0.16);
        }
        div[data-testid="stMetric"] {
            background: linear-gradient(145deg, #131A2A 0%, #192236 100%);
            border: 1px solid rgba(56, 189, 248, 0.22);
            border-radius: 12px;
            padding: 14px 18px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.35);
        }
        div[data-testid="stMetric"] label {
            color: #94A3B8 !important;
            font-size: 0.85rem !important;
            font-weight: 600 !important;
        }
        div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
            color: #38BDF8 !important;
            font-weight: 700 !important;
        }
        button[data-baseweb="tab"] {
            background-color: #131A2A !important;
            border-radius: 8px 8px 0 0 !important;
            color: #CBD5E1 !important;
            padding: 10px 18px !important;
            border: 1px solid rgba(148, 163, 184, 0.15) !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            background: linear-gradient(90deg, rgba(56,189,248,0.18), rgba(99,102,241,0.18)) !important;
            border-bottom: 2px solid #38BDF8 !important;
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }
        div[data-testid="stForm"], details {
            background-color: #111827 !important;
            border: 1px solid rgba(56, 189, 248, 0.2) !important;
            border-radius: 12px !important;
            padding: 12px !important;
        }
        div[data-testid="stDataFrame"] {
            border: 1px solid rgba(148, 163, 184, 0.2);
            border-radius: 10px;
            overflow: hidden;
        }
        .hero-banner {
            background: linear-gradient(135deg, rgba(56, 189, 248, 0.14) 0%, rgba(99, 102, 241, 0.14) 100%);
            border: 1px solid rgba(56, 189, 248, 0.3);
            border-radius: 14px;
            padding: 18px 24px;
            margin-bottom: 18px;
        }
        .hero-banner h2 {
            margin: 0 0 6px 0;
            color: #F8FAFC;
            font-size: 1.55rem;
        }
        .hero-banner p {
            margin: 0;
            color: #CBD5E1;
            font-size: 0.95rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


import home
import dcs
import acpi
import warranty
import manual


def main():
    st.set_page_config(
        page_title="Integrated Asset Management Platform | Buildings A01 & D03",
        page_icon="🏢",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_dark_theme_css()

    if "add_df" not in st.session_state:
        st.session_state["add_df"] = load_backend_excel()

    with st.sidebar:
        st.markdown("## 🏢 Asset Management")
        st.caption("QCS Parameters & ISO 55001 Platform")
        st.markdown("**Scope:** `A01` & `D03` (2 Buildings)")
        st.divider()

        page = st.radio(
            "Dashboard Modules",
            options=[
                "1. Home",
                "2. Framework 1: DCS Audit",
                "3. Framework 2: ACPI Risk",
                "4. Framework 3: Warranty Gate",
                "5. Standards & User Manual",
            ],
            index=0,
        )

        st.divider()
        df_curr = st.session_state["add_df"]
        total_cnt = len(df_curr)
        a01_cnt = int((df_curr["Building"] == "A01").sum()) if total_cnt > 0 else 0
        d03_cnt = int((df_curr["Building"] == "D03").sum()) if total_cnt > 0 else 0

        st.markdown("**Backend Excel Status**")
        st.caption(f"📄 `{os.path.basename(resolve_backend_path())}`")
        st.caption(f"📊 Total: **{total_cnt}** | A01: **{a01_cnt}** | D03: **{d03_cnt}**")

        if st.button("🔄 Reload ", use_container_width=True):
            st.session_state["add_df"] = load_backend_excel()
            st.toast("Reloaded")
            st.rerun()

    if page.startswith("1."):
        home.render()
    elif page.startswith("2."):
        dcs.render()
    elif page.startswith("3."):
        acpi.render()
    elif page.startswith("4."):
        warranty.render()
    elif page.startswith("5."):
        manual.render()


if __name__ == "__main__":
    main()