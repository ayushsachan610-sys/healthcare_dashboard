"""
Healthcare Analytics Dashboard
Run locally:  streamlit run app.py
"""

import io
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Healthcare Analytics Dashboard",
    page_icon="🩺",
    layout="wide",
)

# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------

EXPECTED_COLS = {
    "age": ["age", "patient_age"],
    "gender": ["gender", "sex"],
    "disease": ["disease", "diagnosis", "condition"],
    "bmi": ["bmi", "body_mass_index"],
    "systolic": ["systolic", "systolic_bp", "bp_systolic"],
    "diastolic": ["diastolic", "diastolic_bp", "bp_diastolic"],
    "weight": ["weight", "weight_kg"],
    "height": ["height", "height_cm"],
}


def find_col(df, candidates):
    cols_lower = {c.lower().strip(): c for c in df.columns}
    for cand in candidates:
        if cand in cols_lower:
            return cols_lower[cand]
    return None


def map_columns(df):
    mapping = {}
    for key, candidates in EXPECTED_COLS.items():
        mapping[key] = find_col(df, candidates)
    return mapping


def bmi_category(bmi):
    if pd.isna(bmi):
        return "Unknown"
    if bmi < 18.5:
        return "Underweight"
    if bmi < 25:
        return "Normal"
    if bmi < 30:
        return "Overweight"
    return "Obese"


def bp_category(sys_val, dia_val):
    if pd.isna(sys_val) or pd.isna(dia_val):
        return "Unknown"
    if sys_val < 120 and dia_val < 80:
        return "Normal"
    if sys_val < 130 and dia_val < 80:
        return "Elevated"
    if sys_val < 140 or dia_val < 90:
        return "Hypertension Stage 1"
    if sys_val < 180 or dia_val < 120:
        return "Hypertension Stage 2"
    return "Hypertensive Crisis"


@st.cache_data
def load_sample_data(n=300):
    rng = np.random.default_rng(42)
    genders = rng.choice(["Male", "Female"], size=n)
    diseases = rng.choice(
        ["Diabetes", "Hypertension", "Asthma", "Cardiac Disease", "Obesity", "None"],
        size=n,
        p=[0.15, 0.2, 0.1, 0.1, 0.15, 0.3],
    )
    age = rng.integers(1, 90, size=n)
    height_cm = rng.normal(168, 10, size=n).clip(140, 200)
    weight_kg = rng.normal(70, 15, size=n).clip(35, 150)
    bmi = weight_kg / ((height_cm / 100) ** 2)
    systolic = rng.normal(122, 15, size=n).clip(90, 200)
    diastolic = rng.normal(80, 10, size=n).clip(55, 130)

    return pd.DataFrame(
        {
            "patient_id": [f"P{1000+i}" for i in range(n)],
            "age": age,
            "gender": genders,
            "disease": diseases,
            "height_cm": height_cm.round(1),
            "weight_kg": weight_kg.round(1),
            "bmi": bmi.round(1),
            "systolic": systolic.round(0),
            "diastolic": diastolic.round(0),
        }
    )


# ----------------------------------------------------------------------
# Sidebar - Data Upload
# ----------------------------------------------------------------------

st.sidebar.title("🩺 Data Source")
uploaded_file = st.sidebar.file_uploader(
    "Upload patient data (CSV or Excel)", type=["csv", "xlsx", "xls"]
)
use_sample = st.sidebar.checkbox("Use sample demo data", value=uploaded_file is None)

if uploaded_file is not None:
    try:
        if uploaded_file.name.endswith(".csv"):
            df_raw = pd.read_csv(uploaded_file)
        else:
            df_raw = pd.read_excel(uploaded_file)
        st.sidebar.success(f"Loaded {len(df_raw)} rows from {uploaded_file.name}")
    except Exception as e:
        st.sidebar.error(f"Could not read file: {e}")
        df_raw = load_sample_data()
elif use_sample:
    df_raw = load_sample_data()
else:
    st.info("👈 Upload a patient data file or check 'Use sample demo data' to begin.")
    st.stop()

# ----------------------------------------------------------------------
# Column mapping & cleaning
# ----------------------------------------------------------------------

col_map = map_columns(df_raw)
df = df_raw.copy()

with st.sidebar.expander("🔧 Column Mapping (auto-detected)"):
    for key, col in col_map.items():
        options = ["-- none --"] + list(df.columns)
        default_idx = options.index(col) if col in options else 0
        chosen = st.selectbox(f"{key}", options, index=default_idx, key=f"map_{key}")
        col_map[key] = None if chosen == "-- none --" else chosen

# Derive BMI if missing but height/weight present
if col_map["bmi"] is None and col_map["height"] and col_map["weight"]:
    h = pd.to_numeric(df[col_map["height"]], errors="coerce")
    w = pd.to_numeric(df[col_map["weight"]], errors="coerce")
    df["bmi_calculated"] = (w / ((h / 100) ** 2)).round(1)
    col_map["bmi"] = "bmi_calculated"

for key in ["age", "bmi", "systolic", "diastolic"]:
    if col_map[key] is not None:
        df[col_map[key]] = pd.to_numeric(df[col_map[key]], errors="coerce")

if col_map["bmi"] is not None:
    df["bmi_category"] = df[col_map["bmi"]].apply(bmi_category)

if col_map["systolic"] is not None and col_map["diastolic"] is not None:
    df["bp_category"] = df.apply(
        lambda r: bp_category(r[col_map["systolic"]], r[col_map["diastolic"]]), axis=1
    )

# ----------------------------------------------------------------------
# Sidebar - Filters
# ----------------------------------------------------------------------

st.sidebar.title("🔎 Filters")
filtered_df = df.copy()

if col_map["age"] is not None and df[col_map["age"]].notna().any():
    min_age, max_age = int(df[col_map["age"]].min()), int(df[col_map["age"]].max())
    age_range = st.sidebar.slider("Age range", min_age, max_age, (min_age, max_age))
    filtered_df = filtered_df[
        filtered_df[col_map["age"]].between(age_range[0], age_range[1])
    ]

if col_map["gender"] is not None:
    genders = sorted(df[col_map["gender"]].dropna().unique().tolist())
    selected_genders = st.sidebar.multiselect("Gender", genders, default=genders)
    if selected_genders:
        filtered_df = filtered_df[filtered_df[col_map["gender"]].isin(selected_genders)]

if col_map["disease"] is not None:
    diseases = sorted(df[col_map["disease"]].dropna().unique().tolist())
    selected_diseases = st.sidebar.multiselect("Disease", diseases, default=diseases)
    if selected_diseases:
        filtered_df = filtered_df[filtered_df[col_map["disease"]].isin(selected_diseases)]

# ----------------------------------------------------------------------
# Header
# ----------------------------------------------------------------------

st.title("🩺 Healthcare Analytics Dashboard")
st.caption("Upload patient-level data to explore demographics, disease burden, BMI, and blood pressure trends.")

with st.expander("📄 Preview raw data"):
    st.dataframe(filtered_df.head(50), use_container_width=True)

# ----------------------------------------------------------------------
# KPI Cards
# ----------------------------------------------------------------------

st.subheader("Key Performance Indicators")
k1, k2, k3, k4, k5 = st.columns(5)

total_patients = len(filtered_df)
avg_age = filtered_df[col_map["age"]].mean() if col_map["age"] else np.nan
avg_bmi = filtered_df[col_map["bmi"]].mean() if col_map["bmi"] else np.nan
avg_sys = filtered_df[col_map["systolic"]].mean() if col_map["systolic"] else np.nan
avg_dia = filtered_df[col_map["diastolic"]].mean() if col_map["diastolic"] else np.nan

k1.metric("Total Patients", f"{total_patients:,}")
k2.metric("Average Age", f"{avg_age:,.1f} yrs" if pd.notna(avg_age) else "N/A")
k3.metric("Average BMI", f"{avg_bmi:,.1f}" if pd.notna(avg_bmi) else "N/A")
k4.metric(
    "Avg Blood Pressure",
    f"{avg_sys:,.0f}/{avg_dia:,.0f}" if pd.notna(avg_sys) and pd.notna(avg_dia) else "N/A",
)
if col_map["disease"] is not None and total_patients > 0:
    top_disease = filtered_df[col_map["disease"]].mode()
    top_disease_val = top_disease.iloc[0] if not top_disease.empty else "N/A"
else:
    top_disease_val = "N/A"
k5.metric("Most Common Diagnosis", str(top_disease_val))

st.divider()

# ----------------------------------------------------------------------
# Age Distribution
# ----------------------------------------------------------------------

if col_map["age"] is not None:
    st.subheader("👤 Age Distribution")
    c1, c2 = st.columns([2, 1])
    with c1:
        fig_age = px.histogram(
            filtered_df, x=col_map["age"], nbins=20,
            color=col_map["gender"] if col_map["gender"] else None,
            labels={col_map["age"]: "Age"},
            title="Patient Age Distribution",
        )
        st.plotly_chart(fig_age, use_container_width=True)
    with c2:
        bins = [0, 18, 35, 50, 65, 120]
        labels = ["0-17", "18-34", "35-49", "50-64", "65+"]
        age_group = pd.cut(filtered_df[col_map["age"]], bins=bins, labels=labels)
        age_group_counts = age_group.value_counts().sort_index()
        fig_age_pie = px.pie(
            values=age_group_counts.values, names=age_group_counts.index,
            title="Age Group Share", hole=0.4,
        )
        st.plotly_chart(fig_age_pie, use_container_width=True)

st.divider()

# ----------------------------------------------------------------------
# Disease Distribution
# ----------------------------------------------------------------------

if col_map["disease"] is not None:
    st.subheader("🦠 Disease Distribution")
    c1, c2 = st.columns([2, 1])
    disease_counts = filtered_df[col_map["disease"]].value_counts().reset_index()
    disease_counts.columns = ["Disease", "Count"]
    with c1:
        fig_disease = px.bar(
            disease_counts, x="Disease", y="Count", color="Disease",
            title="Disease / Diagnosis Frequency",
        )
        st.plotly_chart(fig_disease, use_container_width=True)
    with c2:
        fig_disease_pie = px.pie(
            disease_counts, values="Count", names="Disease",
            title="Disease Share", hole=0.4,
        )
        st.plotly_chart(fig_disease_pie, use_container_width=True)

st.divider()

# ----------------------------------------------------------------------
# BMI Analysis
# ----------------------------------------------------------------------

if col_map["bmi"] is not None:
    st.subheader("⚖️ BMI Analysis")
    c1, c2 = st.columns([2, 1])
    with c1:
        fig_bmi = px.histogram(
            filtered_df, x=col_map["bmi"], nbins=25, color="bmi_category",
            title="BMI Distribution",
            labels={col_map["bmi"]: "BMI"},
        )
        st.plotly_chart(fig_bmi, use_container_width=True)
    with c2:
        bmi_cat_counts = filtered_df["bmi_category"].value_counts().reset_index()
        bmi_cat_counts.columns = ["Category", "Count"]
        fig_bmi_cat = px.pie(
            bmi_cat_counts, values="Count", names="Category",
            title="BMI Category Breakdown", hole=0.4,
        )
        st.plotly_chart(fig_bmi_cat, use_container_width=True)

    if col_map["age"] is not None:
        fig_bmi_scatter = px.scatter(
            filtered_df, x=col_map["age"], y=col_map["bmi"],
            color=col_map["gender"] if col_map["gender"] else None,
            title="BMI vs Age", labels={col_map["age"]: "Age", col_map["bmi"]: "BMI"},
        )
        st.plotly_chart(fig_bmi_scatter, use_container_width=True)

st.divider()

# ----------------------------------------------------------------------
# Blood Pressure Analysis
# ----------------------------------------------------------------------

if col_map["systolic"] is not None and col_map["diastolic"] is not None:
    st.subheader("💓 Blood Pressure Analysis")
    c1, c2 = st.columns([2, 1])
    with c1:
        fig_bp = px.scatter(
            filtered_df, x=col_map["systolic"], y=col_map["diastolic"],
            color="bp_category",
            title="Systolic vs Diastolic Blood Pressure",
            labels={col_map["systolic"]: "Systolic", col_map["diastolic"]: "Diastolic"},
        )
        st.plotly_chart(fig_bp, use_container_width=True)
    with c2:
        bp_cat_counts = filtered_df["bp_category"].value_counts().reset_index()
        bp_cat_counts.columns = ["Category", "Count"]
        fig_bp_cat = px.pie(
            bp_cat_counts, values="Count", names="Category",
            title="BP Category Breakdown", hole=0.4,
        )
        st.plotly_chart(fig_bp_cat, use_container_width=True)

st.divider()

# ----------------------------------------------------------------------
# Gender Analysis
# ----------------------------------------------------------------------

if col_map["gender"] is not None:
    st.subheader("🚻 Gender Analysis")
    c1, c2, c3 = st.columns(3)

    gender_counts = filtered_df[col_map["gender"]].value_counts().reset_index()
    gender_counts.columns = ["Gender", "Count"]
    with c1:
        fig_gender = px.pie(
            gender_counts, values="Count", names="Gender",
            title="Gender Split", hole=0.4,
        )
        st.plotly_chart(fig_gender, use_container_width=True)

    if col_map["disease"] is not None:
        with c2:
            fig_gender_disease = px.histogram(
                filtered_df, x=col_map["disease"], color=col_map["gender"],
                barmode="group", title="Disease by Gender",
            )
            st.plotly_chart(fig_gender_disease, use_container_width=True)

    if col_map["bmi"] is not None:
        with c3:
            fig_gender_bmi = px.box(
                filtered_df, x=col_map["gender"], y=col_map["bmi"],
                color=col_map["gender"], title="BMI by Gender",
            )
            st.plotly_chart(fig_gender_bmi, use_container_width=True)

st.divider()
st.caption("Built with Streamlit • For demo/analytics purposes only, not a diagnostic tool.")
