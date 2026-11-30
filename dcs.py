import pandas as pd
import plotly.express as px
import streamlit as st
from app import ALLOWED_BUILDINGS

TIER_1_COLS = [
    "P1_1000_General_ID_Description",
    "P2_1100_Location",
    "P3_1200_Classification_Category",
    "P4_5000_Space_Characteristics",
    "P5_5100_Spatial_Relationships",
    "P6_5200_Space_Requirements",
]

TIER_2_COLS = [
    "P7_2000_Manufacture_Supply",
    "P8_2100_Specifications",
    "P9_2200_Geometry",
    "P10_2300_Warranties",
    "P11_2400_External_References",
]

TIER_3_COLS = [
    "P12_3000_Certification_Compliance",
    "P13_3100_Lifecycle_Maintenance",
    "P14_3200_OM_External_References",
    "P15_4000_Condition",
    "P16_4100_Risk",
    "P17_4200_Financial",
]


def is_populated_series(s: pd.Series) -> pd.Series:
    """Returns 1 where parameter contains verified, non-null data, else 0."""
    return s.apply(
        lambda v: 0 if pd.isna(v) or str(v).strip() in ("", "None", "nan", "null", "N/A", "-") else 1
    )


def compute_dcs_table(df: pd.DataFrame) -> pd.DataFrame:
    """Applies Eq. 4.1 across Tier 1 (6), Tier 2 (5), Tier 3 (6), and Overall (17) parameters."""
    t1_pop = sum(is_populated_series(df[c]) for c in TIER_1_COLS)
    t2_pop = sum(is_populated_series(df[c]) for c in TIER_2_COLS)
    t3_pop = sum(is_populated_series(df[c]) for c in TIER_3_COLS)
    total_pop = t1_pop + t2_pop + t3_pop

    return pd.DataFrame({
        "Building": df["Building"],
        "Asset_ID": df["Asset_ID"],
        "Discipline": df["Discipline"],
        "Tier_1 (x/6)": t1_pop.astype(str) + "/6",
        "DCS_Tier_1 (%)": (t1_pop / 6.0 * 100.0).round(1),
        "Tier_2 (x/5)": t2_pop.astype(str) + "/5",
        "DCS_Tier_2 (%)": (t2_pop / 5.0 * 100.0).round(1),
        "Tier_3 (x/6)": t3_pop.astype(str) + "/6",
        "DCS_Tier_3 (%)": (t3_pop / 6.0 * 100.0).round(1),
        "Total_Populated": total_pop.astype(str) + "/17",
        "Overall_DCS (%)": (total_pop / 17.0 * 100.0).round(1),
        "Info_Drop (%)": (100.0 - (total_pop / 17.0 * 100.0)).round(1),
    })


def render():
    st.markdown(
        """
        <div class="hero-banner">
            <h2>📊 Framework 1:Data Completeness Score (DCS)</h2>
            <p>Find Tier 1 (6 Core/Spatial), Tier 2 (5 Product/Tech), and Tier 3 (6 O&M/Lifecycle) completeness for every asset </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.latex(
        r"DCS = \frac{\sum_{k=1}^{17} I_{k,\text{populated}}}{17} \times 100\% = "
        r"\frac{\text{Tier 1 }(0\text{–}6) + \text{Tier 2 }(0\text{–}5) + \text{Tier 3 }(0\text{–}6)}{17} \times 100\%"
    )

    df = st.session_state["add_df"].copy()
    if df.empty:
        st.warning("No assets found in `ADD_Backend.xlsx`. Please add assets or upload an Excel sheet on the Home page first.")
        return

    # Building-Wise (A01 / D03), Discipline & Completeness Filters
    f1, f2, f3 = st.columns(3)
    bldg_filter = f1.selectbox("Building-Wise Filter", ["All Buildings"] + ALLOWED_BUILDINGS, key="dcs_bldg")
    disc_filter = f2.selectbox("Discipline Filter", ["All Disciplines"] + sorted(df["Discipline"].dropna().astype(str).unique().tolist()), key="dcs_disc")
    status_filter = f3.selectbox(
        "Completeness Filter",
        ["All Assets", "100% Complete (17/17)", "Incomplete (< 100% DCS)"],
        key="dcs_status",
    )

    if bldg_filter != "All Buildings":
        df = df[df["Building"] == bldg_filter]
    if disc_filter != "All Disciplines":
        df = df[df["Discipline"] == disc_filter]

    if df.empty:
        st.info("No assets match the selected filters.")
        return

    dcs_df = compute_dcs_table(df)

    if status_filter == "100% Complete (17/17)":
        dcs_df = dcs_df[dcs_df["Overall_DCS (%)"] == 100.0]
        df = df.loc[dcs_df.index]
    elif status_filter == "Incomplete (< 100% DCS)":
        dcs_df = dcs_df[dcs_df["Overall_DCS (%)"] < 100.0]
        df = df.loc[dcs_df.index]

    if dcs_df.empty:
        st.info("No assets match the completeness filter.")
        return

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Filtered Assets Audited", len(dcs_df))
    k2.metric("Mean Overall DCS", f"{dcs_df['Overall_DCS (%)'].mean():.1f}%")
    k3.metric("Mean Information Drop", f"{dcs_df['Info_Drop (%)'].mean():.1f}%")
    k4.metric("100% Audit-Ready Assets", f"{int((dcs_df['Overall_DCS (%)'] == 100.0).sum())} / {len(dcs_df)}")

    st.divider()

    st.subheader("Asset-by-Asset DCS Score Table")
    st.dataframe(dcs_df, use_container_width=True, hide_index=True)

    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:
        bldg_summary = (
            dcs_df.groupby("Building")[["DCS_Tier_1 (%)", "DCS_Tier_2 (%)", "DCS_Tier_3 (%)", "Overall_DCS (%)"]]
            .mean()
            .reset_index()
            .melt(id_vars="Building", var_name="Tier", value_name="Mean Completeness (%)")
        )
        fig_bldg = px.bar(
            bldg_summary,
            x="Building",
            y="Mean Completeness (%)",
            color="Tier",
            barmode="group",
            text_auto=".1f",
            title="Building-Wise Mean DCS by Tier (A01 vs. D03)",
            template="plotly_dark",
        )
        fig_bldg.update_layout(
            yaxis_range=[0, 110],
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(19,26,42,0.65)",
        )
        st.plotly_chart(fig_bldg, use_container_width=True)

    with col_chart2:
        all_p_cols = TIER_1_COLS + TIER_2_COLS + TIER_3_COLS
        param_rates = [
            {
                "Parameter": col.split("_")[0] + " (" + col.split("_")[1] + ")",
                "Fill Rate (%)": round(is_populated_series(df[col]).mean() * 100.0, 1),
            }
            for col in all_p_cols
        ]
        param_df = pd.DataFrame(param_rates)
        fig_param = px.bar(
            param_df,
            x="Parameter",
            y="Fill Rate (%)",
            text_auto=".0f",
            title="Parameter-Level Fill Rate(%)",
            template="plotly_dark",
            color="Fill Rate (%)",
            color_continuous_scale="Tealgrn",
        )
        fig_param.update_layout(
            yaxis_range=[0, 110],
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(19,26,42,0.65)",
        )
        st.plotly_chart(fig_param, use_container_width=True)