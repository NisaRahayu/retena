# Retena – Customer Retention

Retena is an interactive customer retention dashboard built with Python and Streamlit. It transforms customer data and machine learning predictions into actionable insights to help businesses understand churn behavior, identify at-risk customers, and explore retention strategies.

## Features

- **Overview** – Monitor customer retention, churn rates, high-risk segments, and key business insights.
- **Churn Drivers** – Explore customer characteristics and behavioral patterns associated with churn.
- **Priority List** – Identify and prioritize customers with higher predicted churn probabilities.
- **Customer Scoring** – Evaluate churn risk for existing customer profiles and compare what-if scenarios.
- **New Customer** – Estimate churn probability for a manually entered customer profile.
- **Simulator** – Explore campaign scenarios, intervention costs, and potential retention value.
- **Model & Method** – Review model performance, evaluation metrics, feature importance, and methodology.
- **Data & Quality** – Inspect data quality, exploratory analysis, and preprocessing information.

## Tech Stack

- Python
- Pandas & NumPy
- Scikit-learn
- Joblib
- Plotly
- Streamlit

## Project Structure

```text
Retena/
├── app.py
├── requirements.txt
├── README.md
├── Dashboard_Data/
│   ├── 01_Business_Audit/
│   ├── 02_Exploratory_Analysis/
│   ├── 03_Model_Ready_Data/
│   ├── 04_Model_Development/
│   ├── 05_Final_Evaluation/
│   └── Models/
└── notebooks/
```

## Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/NisaRahayu/retena.git
cd Retena
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

**Windows:**
```bash
.venv\\Scripts\\activate
```

**macOS / Linux:**
```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
streamlit run app.py
```

The dashboard will be available at:

`http://localhost:8501`