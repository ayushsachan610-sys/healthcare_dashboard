# 🩺 Healthcare Analytics Dashboard

An interactive Streamlit dashboard for exploring patient data: age distribution,
disease distribution, BMI analysis, blood pressure analysis, gender analysis,
and summary KPI cards.

## Features
- CSV/Excel patient data upload (with auto column detection + manual mapping)
- Built-in sample/demo dataset if you don't have data handy
- KPI cards: total patients, average age, average BMI, average BP, top diagnosis
- Age distribution (histogram + age-group pie chart)
- Disease distribution (bar chart + pie chart)
- BMI analysis (histogram, category breakdown, BMI vs age scatter)
- Blood pressure analysis (systolic vs diastolic scatter, category breakdown)
- Gender analysis (split, disease by gender, BMI by gender)
- Sidebar filters: age range, gender, disease

## Expected Data Columns (flexible / auto-detected)
The app tries to auto-detect these columns (case-insensitive, common aliases supported).
You can also remap any column manually in the sidebar.

| Field      | Accepted column names                          |
|------------|--------------------------------------------------|
| Age        | age, patient_age                                  |
| Gender     | gender, sex                                       |
| Disease    | disease, diagnosis, condition                     |
| BMI        | bmi, body_mass_index (or auto-calculated from height/weight) |
| Systolic   | systolic, systolic_bp, bp_systolic                |
| Diastolic  | diastolic, diastolic_bp, bp_diastolic             |
| Height     | height, height_cm                                 |
| Weight     | weight, weight_kg                                 |

If no file is uploaded, a synthetic sample dataset of 300 patients is generated automatically.

---

## 1. Run locally in VS Code

### Prerequisites
- Python 3.9+ installed
- VS Code with the Python extension

### Steps
```bash
# 1. Open this folder in VS Code
code .

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
streamlit run app.py
```

The app will open automatically at `http://localhost:8501`.

---

## 2. Push to GitHub

```bash
# Initialize git (skip if already a repo)
git init

# Add all files
git add .
git commit -m "Initial commit: Healthcare Analytics Dashboard"

# Create a new repo on GitHub first (via github.com), then:
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
```

> Tip: `.csv`/`.xlsx` files and your virtual environment are excluded via `.gitignore`
> so you don't accidentally commit patient data or local packages.

---

## 3. Deploy on Streamlit Community Cloud

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **"New app"**.
3. Select your repository, branch (`main`), and set the main file path to `app.py`.
4. Click **Deploy**. Streamlit Cloud will install `requirements.txt` and launch the app.
5. Any future `git push` to `main` will auto-redeploy the app.

---

## Project Structure
```
healthcare-dashboard/
├── app.py                     # Main Streamlit application
├── requirements.txt           # Python dependencies
├── .streamlit/
│   └── config.toml            # Theme configuration
├── .gitignore
└── README.md
```

## Notes
- This dashboard is for analytics/demo purposes only and is **not** a diagnostic or
  clinical decision-making tool.
- Do not upload real patient-identifiable data to a public GitHub repo or public
  Streamlit Cloud deployment. Use de-identified/synthetic data for public demos,
  and keep any real PHI on a private, access-controlled deployment (HIPAA compliance
  is your responsibility as the deployer).
