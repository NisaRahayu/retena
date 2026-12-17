import os
import json
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit import config as _cfg
for _k, _v in {"base": "light", "primaryColor": "#4F46E5", "backgroundColor": "#F3F5FC",
               "secondaryBackgroundColor": "#FFFFFF", "textColor": "#111827"}.items():
    _cfg.set_option(f"theme.{_k}", _v)

APP_NAME = "Retena"
st.set_page_config(page_title=f"{APP_NAME} · Customer Retention", page_icon="🔷", layout="wide")
ROOT = Path(os.getenv("DASHBOARD_DATA", Path(__file__).parent / "Dashboard_Data"))
BLUE, PINK, ORANGE, GREEN, INK = "#1F5BFF", "#FF3D8B", "#F59E0B", "#12A84B", "#111318"

PALETTE = ["#4F46E5", "#06B6D4", "#8B5CF6", "#EC4899", "#F59E0B", "#10B981", "#3B82F6", "#F43F5E"]
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&display=swap');
html,body,[class*="st-"]:not([data-testid="stIconMaterial"]){font-family:'Geist',sans-serif}
.stApp{background:#F3F5FC;color:#111827}
[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#14163A,#2A2470)}
[data-testid="stSidebar"] *{color:#E8E9FF}
.hero{background:linear-gradient(110deg,#4F46E5,#8B5CF6 55%,#EC4899);border-radius:22px;padding:24px 30px;margin-bottom:18px}
.hero h2,.hero p{color:#fff;margin:0;padding:0}.hero p{opacity:.9;margin-top:6px}
[data-testid="stPlotlyChart"],[data-testid="stExpander"]{background:#fff;border-radius:18px;overflow:hidden;box-shadow:0 8px 24px -18px #312E81}
.note{background:#fff;border-left:6px solid #8B5CF6;border-radius:14px;padding:14px 18px;margin:8px 0 14px;color:#111827}
.tile{background:#fff;border-top:6px solid;border-radius:16px;padding:16px 18px;min-height:140px;color:#111827}
</style>""", unsafe_allow_html=True)

st.markdown("""<style>
[data-testid="stMain"] :is(label,[data-testid="stWidgetLabel"] p,h3,summary,summary p,[data-testid="stMarkdownContainer"]>p){color:#111827}
.stButton button,.stDownloadButton button{background:linear-gradient(90deg,#4338CA,#7C3AED);border:0;border-radius:12px;padding:.6rem 1.3rem}
.stButton button *,.stDownloadButton button *{color:#fff!important;font-weight:600}
.stButton button:hover,.stDownloadButton button:hover{filter:brightness(1.12)}
[data-testid="stNumberInput"] :is(input,button),[data-baseweb="select"]>div{background:#fff!important;color:#111827!important}
[data-baseweb="select"] svg,[data-testid="stNumberInput"] svg{fill:#4338CA}
[data-baseweb="popover"] :is(ul,li){background:#fff;color:#111827}
[data-baseweb="popover"] li:hover{background:#EEF2FF}
[data-baseweb="tag"]{background:#4338CA!important} [data-baseweb="tag"] :is(span,svg){color:#fff!important;fill:#fff}
[data-testid="stTabs"] button{background:#fff;border-radius:12px 12px 0 0;padding:0 18px}
[data-testid="stTabs"] button p{color:#374151} [data-testid="stTabs"] button[aria-selected="true"] p{color:#4338CA;font-weight:700}
.hero{background:radial-gradient(circle at 88% 20%,rgba(255,255,255,.28),transparent 28%),linear-gradient(115deg,#312E81,#6D28D9 55%,#BE185D);box-shadow:0 18px 40px -22px #4C1D95}
[data-testid="stMetric"]{transition:transform .15s} [data-testid="stMetric"]:hover{transform:translateY(-3px)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px;margin:10px 0 18px}
.ins{background:#fff;border:1px solid #E0E7FF;border-radius:18px;padding:18px;color:#111827;box-shadow:0 10px 26px -20px #312E81}
.ins b{color:#4338CA;font-size:1.02rem}.ins p{margin:8px 0 0;line-height:1.55}
.ins .act{background:#EEF2FF;border-radius:10px;padding:9px 11px;color:#312E81}
</style>""", unsafe_allow_html=True)

def insights(title, items):
    st.subheader(title)
    st.markdown('<div class="grid">' + "".join(
        f'<div class="ins"><b>{t}</b><p>{m}</p><p class="act"><strong>Decision:</strong> {a}</p></div>' for t, m, a in items) + "</div>", unsafe_allow_html=True)

HOWTO = {
 "Actual churn by risk segment (%)": "Taller bars mean the segment really does lose more customers. A clear step from Low to High shows the score can rank customers.",
 "Where the churners are": "Share of all churners per segment. A large Low slice means many leavers give weak warning signals.",
 "What the model relies on most (drop in ROC-AUC)": "The longer the bar, the more accuracy is lost without that variable. It shows reliance, not cause.",
 "Correlation matrix": "Values near +1 or -1 move together; near 0 means little linear or rank relationship.",
 "Net value by threshold": "The peak is the most profitable cut-off under your assumptions. A flat peak gives room to match team capacity.",
 "Threshold trade-off": "Precision is the share of contacts that are real churners; recall is the share of churners reached.",
 "Confusion matrix (threshold 0.50)": "Bottom-left is missed churners (lost revenue); top-right is unnecessary contacts (wasted cost).",
 "Calibration: predicted vs actual": "The closer to the dotted line, the more a 70% score really means about 7 in 10 leave.",
 "Metrics across models": "Compare gaps, not only the winner. Small gaps favour the model that is easier to run and explain.",
 "Built-in feature importance": "Which inputs the model uses most. Check that none would be unavailable or unfair at decision time."}

st.markdown("""<style>
[data-testid="stElementContainer"]:has(style){display:none}
[data-testid="stMainBlockContainer"],.block-container{padding-top:3.2rem!important;max-width:1440px}
[data-testid="stSidebarHeader"]{height:2.5rem;padding-bottom:0}
.hero{display:flex;flex-wrap:wrap;gap:18px;justify-content:space-between;align-items:center;
 background:linear-gradient(rgba(255,255,255,.06) 1px,transparent 1px) 0 0/26px 26px,linear-gradient(90deg,rgba(255,255,255,.06) 1px,transparent 1px) 0 0/26px 26px,linear-gradient(115deg,#1E1B4B,#4C1D95 55%,#9D174D)}
.chips{display:flex;flex-wrap:wrap;gap:10px}
.chip{background:rgba(255,255,255,.13);border:1px solid rgba(255,255,255,.25);border-radius:16px;padding:10px 16px;min-width:118px}
.chip span{display:block;color:#DDD6FE;font-size:.78rem}.chip b{color:#fff;font-size:1.45rem}
.ins{border-top:4px solid #6366F1;transition:.18s}.ins:hover{transform:translateY(-4px)}
.ins:nth-child(3n+2){border-top-color:#06B6D4}.ins:nth-child(3n){border-top-color:#EC4899}
[data-testid="stTabs"] [role="tablist"]{gap:8px;background:#E7E9FB;padding:6px;border-radius:14px;width:fit-content}
[data-testid="stTabs"] button{border-radius:10px}[data-testid="stTabs"] button[aria-selected="true"]{background:#fff}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"]{display:none}
</style>""", unsafe_allow_html=True)

st.markdown("""<style>
[data-testid="stMetric"]{background:#fff;border:1px solid #E5E7F2;border-top:3px solid #4F46E5;border-radius:16px;padding:18px 20px;box-shadow:0 12px 30px -24px #1E1B4B}
[data-testid="stColumn"]:nth-of-type(2) [data-testid="stMetric"]{border-top-color:#0891B2}
[data-testid="stColumn"]:nth-of-type(3) [data-testid="stMetric"]{border-top-color:#DB2777}
[data-testid="stColumn"]:nth-of-type(4) [data-testid="stMetric"]{border-top-color:#D97706}
[data-testid="stMetricLabel"] p{color:#64748B!important;font-size:.88rem}
[data-testid="stMetricValue"]{color:#0F172A;font-weight:600}
[data-testid="stSidebar"]{background:#0F1730;border-right:1px solid #1E2A4A}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.4rem}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"]{margin-bottom:0!important}
[data-testid="stSidebar"] .stButton button{min-height:2.6rem;margin:0}
[data-testid="stSidebar"] .stButton button{width:100%;justify-content:flex-start;background:transparent;border:0;border-radius:10px;padding:.55rem .8rem;box-shadow:none}
[data-testid="stSidebar"] .stButton button>div{justify-content:flex-start}
[data-testid="stSidebar"] .stButton button *{color:#AEB9D6!important;font-weight:500}
[data-testid="stSidebar"] .stButton button:hover{background:#1A2544}
[data-testid="stSidebar"] .stButton button[kind="primary"]{background:#242F5C;box-shadow:inset 3px 0 0 #818CF8}
[data-testid="stSidebar"] .stButton button[kind="primary"] *{color:#fff!important}
.brand{display:flex;gap:12px;align-items:center;padding:0 4px 18px;border-bottom:1px solid #1E2A4A}
.brand i{width:38px;height:38px;border-radius:11px;background:linear-gradient(135deg,#6366F1,#22D3EE);display:flex;align-items:center;justify-content:center;font-style:normal;font-weight:700;color:#fff}
.brand b{display:block;font-size:1.25rem;color:#fff}.brand span{font-size:.78rem;color:#8593B8}
.navhead{font-size:.8rem;font-weight:600;line-height:1.2rem;color:#7F8DB5!important;padding:0 10px;margin:18px 0 6px}
.hero{background:linear-gradient(120deg,#111C3A,#27306B 70%,#3B3A8F)!important;box-shadow:0 18px 40px -28px #0F172A!important;border-radius:18px}
</style>""", unsafe_allow_html=True)

LAYOUT = {
 "01_Business_Audit": "customer_master_data business_overview data_dictionary missing_values_audit target_distribution initial_feature_summary audit_metadata.json",
 "02_Exploratory_Analysis": "data_quality_summary target_profile numeric_summary feature_summary categorical_statistical_tests numeric_statistical_tests pearson_correlation spearman_correlation grouped_numeric_summary outlier_audit eda_metadata.json age_activity_profile geography_product satisfaction_activity",
 "03_Model_Ready_Data": "full_customer_features train_raw test_raw X_train_processed X_test_processed y_train y_test feature_schema transformed_feature_names preprocessing_metadata.json",
 "04_Model_Development": "model_cv_comparison hyperparameter_tuning_results selected_model_summary model_comparison_chart_data all_tuned_models.json model_metadata.json",
 "05_Final_Evaluation": "final_test_metrics confusion_matrix threshold_diagnostics customer_churn_predictions_test customer_risk_detail_test risk_segment_summary model_feature_importance permutation_feature_importance dashboard_kpis final_evaluation_summary.json model_card.json"}
PATHS = {f: ROOT / d / f for d, names in LAYOUT.items() for f in (n if "." in n else n + ".csv" for n in names.split())}

@st.cache_data
def load(name):
    path = PATHS[name]
    if not path.exists():
        return None
    return json.loads(path.read_text()) if path.suffix == ".json" else pd.read_csv(path)

def need(name):
    df = load(name)
    if df is None:
        st.info(f"Missing file: {PATHS[name]}")
    return df

def decide(meaning, action):
    note(f"<b>What it means:</b> {meaning}<br><b>Recommended decision:</b> {action}")

def section(name, title, meaning):
    d = need(name)
    if d is None:
        return
    with st.expander(title):
        st.markdown(meaning)
        if isinstance(d, pd.DataFrame):
            st.dataframe(d.head(500), hide_index=True, use_container_width=True)
        else:
            st.json(d)

DERIVED = ["AgeGroup", "HasZeroBalance", "HasMultipleProducts"]

def add_customer_features(data):
    """Same formulas as notebook 03."""
    data = data.copy()
    data["AgeGroup"] = pd.cut(data["Age"], bins=[-np.inf, 25, 35, 45, 55, 65, np.inf],
                              labels=["<=25", "26-35", "36-45", "46-55", "56-65", "66+"]).astype(str)
    data["HasZeroBalance"] = (data["Balance"].fillna(0) == 0).astype("int8")
    data["HasMultipleProducts"] = (data["NumOfProducts"] > 1).astype("int8")
    return data

@st.cache_resource
def get_model():
    import joblib
    return joblib.load(ROOT / "Models" / "best_churn_model_cv.joblib")

def note(text):
    st.markdown(f'<div class="note">{text}</div>', unsafe_allow_html=True)

def plot(fig, title, h=360):
    fig.update_layout(title=title, height=h, template="plotly_white", colorway=PALETTE,
                      font=dict(family="Geist", color="#111827"), paper_bgcolor="#fff", plot_bgcolor="#fff",
                      margin=dict(l=20, r=20, t=60, b=20), legend=dict(orientation="h"))
    st.plotly_chart(fig, use_container_width=True, theme=None)
    if title in HOWTO:
        st.caption("How to read: " + HOWTO[title])

def bars(x, y, color=None, text=None, horizontal=False):
    color = color or [PALETTE[i % len(PALETTE)] for i in range(len(x))]
    kw = dict(x=y, y=x, orientation="h") if horizontal else dict(x=x, y=y)
    return go.Figure(go.Bar(**kw, text=text, textposition="auto", marker=dict(color=color, cornerradius=8)))

pred = load("customer_risk_detail_test.csv")
if pred is None:
    pred = need("customer_churn_predictions_test.csv")
master = need("customer_master_data.csv")
if pred is None or master is None:
    st.stop()
y, p = pred["Actual_Exited"].to_numpy(), pred["Churn_Probability"].to_numpy()
pred["Segment"] = np.select([p >= .6, p >= .3], ["High", "Medium"], "Low")

def at(t):
    flag = p >= t
    tp = int((flag & (y == 1)).sum())
    return int(flag.sum()), tp, tp / max(flag.sum(), 1), tp / max(y.sum(), 1)

PAGES = {
    "Overview": ("📊", "Portfolio health, churn risk and where to act first"),
    "Churn drivers": ("🔍", "Which customers leave, and what is associated with it"),
    "Priority list": ("🎯", "The retention team's work queue, highest risk first"),
    "Customer scoring": ("👤", "What-if analysis for an existing customer"),
    "New customer": ("➕", "Score a customer profile you define"),
    "Simulator": ("🧮", "Trade off outreach cost against retained value"),
    "Model & method": ("🤖", "How reliable the model is, and its limits"),
    "Data & quality": ("🗂️", "The data behind every number")}
NAV = {"Insights": {"Overview": "dashboard", "Churn drivers": "query_stats", "Priority list": "format_list_numbered"},
       "Decision tools": {"Customer scoring": "person_search", "New customer": "person_add", "Simulator": "tune"},
       "Governance": {"Model & method": "verified", "Data & quality": "database"}}
st.session_state.setdefault("page", "Overview")

def go_to(name):
    st.session_state.page = name

page = st.session_state.page
with st.sidebar:
    st.markdown(f'<div class="brand"><i>{APP_NAME[0]}</i><div><b>{APP_NAME}</b><span>Customer retention console</span></div></div>', unsafe_allow_html=True)
    for group, items in NAV.items():
        st.markdown(f'<div class="navhead">{group}</div>', unsafe_allow_html=True)
        for name, icon in items.items():
            st.button(name, key=f"nav_{icon}", icon=f":material/{icon}:", on_click=go_to, args=(name,),
                      type="primary" if name == page else "secondary", use_container_width=True)
metrics = load("final_test_metrics.csv")
auc = dict(zip(metrics.Metric, metrics.Value)).get("ROC_AUC") if metrics is not None else None
chips = [("Customers", f"{len(master):,}"), ("Churn rate", f"{master.Exited.mean():.1%}"),
         ("High-risk (test)", f"{(p >= .6).sum():,}"), ("Model ROC-AUC", f"{auc:.3f}" if auc else "n/a")]
st.markdown(f'<div class="hero"><div><h2>{page}</h2><p>{PAGES[page][1]}</p></div><div class="chips">'
            + "".join(f'<div class="chip"><span>{k}</span><b>{v}</b></div>' for k, v in chips) + "</div></div>", unsafe_allow_html=True)
if page == "Overview":
    high = pred[pred.Segment == "High"]
    k = st.columns(4)
    k[0].metric("Churn rate (all data)", f"{master.Exited.mean():.1%}", help=f"{len(master):,} customers")
    k[1].metric("High-risk customers", f"{len(high):,}", help="Probability ≥ 60% in the test set")
    k[2].metric("Actual churn in that group", f"{high.Actual_Exited.mean():.1%}" if len(high) else "-")
    lift = high.Actual_Exited.mean() / y.mean() if len(high) else 0
    k[3].metric("Lift vs random selection", f"{lift:.1f}×")
    rate, hr = master.Exited.mean(), high.Actual_Exited.mean() if len(high) else 0
    reach = high.Actual_Exited.sum() / max(y.sum(), 1)
    items = [
        ("Churn rate", f"About {rate * 100:.0f} in every 100 customers have left ({master.Exited.sum():,} people).", f"Set a retention target in points. Each point is about {len(master) / 100:,.0f} customers."),
        ("High-risk volume", f"{len(high):,} of {len(pred):,} scored customers ({len(high) / len(pred):.1%}) are high risk.", "Size outreach staffing to this number for each scoring cycle."),
        ("Accuracy of the alert", f"Of every 10 high-risk customers, about {hr * 10:.0f} actually left.", "Personal contact is justified here; use cheap channels for weaker signals."),
        ("Targeting gain", f"Targeting by score finds {lift:.1f} times as many churners as random calling.", "Replace blanket campaigns with score-based lists."),
        ("Churners still missed", f"{1 - reach:.1%} of churners fall outside the high-risk group.", "Add a low-cost programme for medium risk so these are not ignored.")]
    if "Balance" in pred:
        share_bal = high.Balance.sum() / max(pred.Balance.sum(), 1)
        items.append(("Money exposed", f"High-risk customers hold {share_bal:.1%} of scored balances.", "Rank cases by risk × balance so the largest exposures are handled first."))
    insights("What these numbers mean", items)
    g = pred.groupby("Segment").Actual_Exited.agg(["size", "mean", "sum"]).reindex(["Low", "Medium", "High"]).fillna(0)
    a, b = st.columns([3, 2])
    with a:
        plot(bars(list(g.index), g["mean"] * 100, [GREEN, ORANGE, PINK], [f"{v:.1%}" for v in g["mean"]]), "Actual churn by risk segment (%)")
    with b:
        plot(go.Figure(go.Pie(labels=list(g.index), values=g["sum"], hole=.68, sort=False,
                              marker_colors=[GREEN, ORANGE, PINK])), "Where the churners are")
    share = (len(high) / len(p), high.Actual_Exited.sum() / max(y.sum(), 1))
    note(f"<b>In practice:</b> contacting {share[0]:.1%} of customers (high risk) reaches {share[1]:.1%} of all churners in the test set.")
    decide(f"The high-risk group holds {lift:.1f} times more churners than a random selection.",
           "Give retention capacity to this group first; extend to medium risk only if the simulated net value is positive.")
    section("business_overview.csv", "Customer portfolio overview", "The number of churners sets how large a retention budget is worth discussing.")
    section("risk_segment_summary.csv", "Risk segment detail", "If average probability is close to actual churn, the scores are sound enough for prioritisation.")
    section("dashboard_kpis.csv", "Evaluation KPIs", "Official notebook 05 summary, for checking the cards above.")
    st.subheader("Risk hotspots: age × products")
    age = pd.cut(master.Age, [0, 30, 40, 50, 60, 200], labels=["≤30", "31–40", "41–50", "51–60", ">60"])
    cell = master.groupby([age, master.NumOfProducts], observed=True).Exited.agg(["mean", "size"])
    rate_m, n_m = cell["mean"].unstack() * 100, cell["size"].unstack()
    labels = [[f"{r:.0f}%<br>n={n:,.0f}" if pd.notna(r) else "" for r, n in zip(rr, nn)] for rr, nn in zip(rate_m.values, n_m.values)]
    plot(go.Figure(go.Heatmap(z=rate_m.values, x=[f"{c} product(s)" for c in rate_m.columns], y=rate_m.index.astype(str),
                              text=labels, texttemplate="%{text}", colorscale="Sunsetdark", xgap=4, ygap=4)), "Churn rate (%) by age group and product count", 420)
    big_cells = cell[cell["size"] >= 50]
    if len(big_cells):
        extra = (big_cells["mean"] - master.Exited.mean()) * big_cells["size"]
        (ag, np_), top_row = extra.idxmax(), big_cells.loc[extra.idxmax()]
        decide(f"Age {ag} with {np_} product(s) is the costliest hotspot: {top_row['mean']:.1%} churn across {top_row['size']:,.0f} customers, about {extra.max():,.0f} more leavers than average.",
               "Make this the first campaign segment, with its own offer, owner and monthly churn target.")
    st.subheader("Recommended actions")
    for col, (s, t) in zip(st.columns(3), [("High risk", "Review manually, find service or product issues, then offer incentives."),
                                          ("Medium risk", "Monitor activity and send a personal message or service check-in."),
                                          ("Low risk", "Keep service quality high and avoid unnecessary incentives.")]):
        color = [PINK, ORANGE, GREEN][["High risk", "Medium risk", "Low risk"].index(s)]
        col.markdown(f'<div class="tile" style="border-color:{color}"><b>{s}</b><br><br>{t}</div>', unsafe_allow_html=True)
    st.caption("These actions are not causal conclusions. A/B test them before scaling.")

elif page == "Churn drivers":
    m = master.copy()
    m["Age group"] = pd.cut(m.Age, [0, 30, 40, 50, 60, 200], labels=["≤30", "31–40", "41–50", "51–60", ">60"]).astype(str)
    dims = {"Age group": "Age group", "Number of products": "NumOfProducts", "Country": "Geography",
            "Gender": "Gender", "Active member (1 = yes)": "IsActiveMember"}
    label = st.selectbox("View churn by", list(dims))
    g = m.groupby(dims[label]).Exited.agg(["mean", "size"])
    if label == "Age group":
        g = g.reindex(["≤30", "31–40", "41–50", "51–60", ">60"]).dropna()
    plot(bars(g.index.astype(str), g["mean"] * 100, text=[f"{v:.1%} (n={n:,.0f})" for v, n in zip(g["mean"], g["size"])]), f"Churn rate by {label.lower()} (%)")
    top = g["mean"].idxmax()
    note(f"<b>{top}</b> has the highest churn: {g['mean'].max():.1%} against an average of {m.Exited.mean():.1%}. This is association, not cause.")
    actions = {"Age group": "Design offers and service for this age group, then pilot them.",
               "Number of products": "Audit experience and product fit for this group before pushing cross-sell.",
               "Country": "Compare service, pricing and competitors in this country, and name a regional owner.",
               "Gender": "Use this to find unmet needs, not to treat people differently.",
               "Active member (1 = yes)": "Build an activation programme triggered when a customer's activity drops."}
    decide(f"In group {top}, churn differs from average by {(g['mean'].max() - m.Exited.mean()) * 100:+.1f} points.", actions[label])
    t2 = g.assign(excess=(g["mean"] - m.Exited.mean()) * g["size"])
    big, worst = t2.excess.idxmax(), t2["mean"].idxmax()
    insights("Where to focus", [
        ("Highest intensity", f"{worst} churns at {t2.loc[worst, 'mean']:.1%}.", "Investigate the root cause here; a targeted pilot gives the clearest signal."),
        ("Largest business impact", f"{big} has about {max(t2.excess.max(), 0):,.0f} more churners than it would at the average rate.", "Put the main budget here. Rate alone can point to a group too small to matter.")])
    st.dataframe(pd.DataFrame({"Group": t2.index.astype(str), "Customers": t2["size"], "Churn (%)": (t2["mean"] * 100).round(1),
                               "Excess churners": t2.excess.round(0),
                               "Priority": np.where(t2.excess > 0, np.where(t2["mean"] > 1.5 * m.Exited.mean(), "Act first", "Improve"), "Maintain")}),
                 hide_index=True, use_container_width=True)
    imp = need("permutation_feature_importance.csv")
    if imp is not None:
        d = imp.nlargest(8, "Importance_Mean").iloc[::-1]
        plot(bars(d.Feature, d.Importance_Mean, horizontal=True), "What the model relies on most (drop in ROC-AUC)")
    st.subheader("Relationships between variables")
    method = st.radio("Correlation", ["spearman", "pearson"], horizontal=True)
    c = need(f"{method}_correlation.csv")
    if c is not None:
        c = c.set_index(c.columns[0])
        plot(go.Figure(go.Heatmap(z=c.values, x=c.columns, y=c.index, zmin=-1, zmax=1, colorscale="RdBu")), "Correlation matrix", 520)
        if "Exited" in c:
            r = c["Exited"].drop("Exited").dropna()
            best = r.abs().idxmax()
            decide(f"{best} is most closely linked to churn (r = {r[best]:+.2f}).", "Monitor this variable, and test the cause before setting policy.")
    for f in sorted((ROOT / "02_Exploratory_Analysis" / "categorical_churn_profiles").glob("*.csv")):
        with st.expander(f.stem.replace("_", " ").capitalize()):
            st.markdown("Look for categories with high churn **and** many customers: fixes there reach furthest.")
            st.dataframe(pd.read_csv(f), hide_index=True, use_container_width=True)
    section("grouped_numeric_summary.csv", "Numeric profile: retained vs churned", "Large gaps between the two groups can become early-warning rules.")
    for f, t in [("age_activity_profile", "Age × activity"), ("geography_product", "Country × product"), ("satisfaction_activity", "Satisfaction × activity")]:
        if load(f + ".csv") is not None:
            section(f + ".csv", t, "Combining two factors narrows campaign targeting.")
    with st.expander("Technical detail: statistical tests"):
        for f in ["categorical_statistical_tests.csv", "numeric_statistical_tests.csv"]:
            t = need(f)
            if t is not None:
                st.dataframe(t, hide_index=True, use_container_width=True)
        st.write("Chi-square and Cramér’s V for categorical variables; Mann-Whitney U and rank-biserial for numeric ones.")

elif page == "Priority list":
    seg = st.multiselect("Risk segment", ["High", "Medium", "Low"], default=["High"])
    d = pred[pred.Segment.isin(seg)].sort_values("Churn_Probability", ascending=False)
    cols = [c for c in ["CustomerId", "Test_Record_ID", "Churn_Probability", "Segment", "Age", "Geography", "NumOfProducts", "IsActiveMember", "Balance"] if c in d]
    k = st.columns(3)
    k[0].metric("Customers in list", f"{len(d):,}")
    if "Balance" in d:
        k[1].metric("Total balance", f"{d.Balance.sum():,.0f}")
        k[2].metric("Risk-weighted balance", f"{(d.Balance * d.Churn_Probability).sum():,.0f}", help="Sum of balance × churn probability; not a certain loss")
    if len(d):
        top20 = d.head(max(len(d) // 5, 1))
        items = [("Expected churners", f"Probabilities add up to about {d.Churn_Probability.sum():,.0f} likely leavers among {len(d):,} customers.", "Use this as the base for the campaign's save target."),
                 ("Start at the top", f"The first {len(top20):,} customers average {top20.Churn_Probability.mean():.0%} churn probability.", "Assign these to experienced relationship managers this week.")]
        if "Geography" in d:
            c0 = d.Geography.value_counts()
            items.append(("Concentration", f"{c0.index[0]} accounts for {c0.iloc[0] / len(d):.0%} of this list.", "Check staffing and local issues in that market first."))
        insights("How to use this list", items)
    st.dataframe(d[cols], hide_index=True, use_container_width=True, height=440,
                 column_config={"Churn_Probability": st.column_config.ProgressColumn("Probability", min_value=0, max_value=1, format="%.2f")})
    st.download_button("Download list (CSV)", d[cols].to_csv(index=False), "priority_list.csv")
    note("This list comes from the test set, to demonstrate how a retention queue would work.")

elif page == "Customer scoring":
    path = ROOT / "Models" / "best_churn_model_cv.joblib"
    test = need("test_raw.csv")
    if not path.exists() or test is None:
        st.info(f"Requires {path} and test_raw.csv.")
        st.stop()
    try:
        import joblib
        model = st.cache_resource(joblib.load)(path)
        cols = list(model.feature_names_in_)
        i = st.number_input("Customer row in the test set", 0, len(test) - 1, 0)
        row = test.iloc[[i]][cols]
        st.caption("Edit values to test a what-if scenario.")
        edited = st.data_editor(row, disabled=DERIVED, hide_index=True, use_container_width=True, key=f"row{i}")
        before, after = model.predict_proba(row)[0, 1], model.predict_proba(add_customer_features(edited)[cols])[0, 1]
        k = st.columns(2)
        k[0].metric("Current probability", f"{before:.1%}")
        k[1].metric("After scenario", f"{after:.1%}", f"{(after - before) * 100:+.1f} points", delta_color="inverse")
        decide("This customer's risk is " + ("high." if after >= .6 else "medium." if after >= .3 else "low."),
               "Contact them personally." if after >= .6 else "Add to monitoring." if after >= .3 else "No incentive needed.")
        st.caption("Score changes show model behaviour, not a guaranteed effect. Derived features are recalculated automatically.")
    except Exception as e:
        st.error(f"Model could not be used: {e}. Match the scikit-learn version used in Colab.")

elif page == "New customer":
    st.subheader("Define the customer")

    def number(label, col, step=1):
        v = master[col].dropna()
        kind = type(step)
        return st.slider(label, kind(v.min()), kind(np.ceil(v.max())), kind(round(v.median() / step) * step), step)

    def choose(label, col):
        options = sorted(master[col].dropna().unique())
        return st.selectbox(label, options, index=options.index(master[col].mode()[0]))

    yes = lambda v: "Yes" if v else "No"
    a, b, c = st.columns(3)
    with a.container(border=True):
        st.markdown("**Profile**")
        row = {"Geography": choose("Country", "Geography"), "Gender": choose("Gender", "Gender"),
               "Age": number("Age", "Age"), "CreditScore": number("Credit score", "CreditScore")}
    with b.container(border=True):
        st.markdown("**Financials**")
        row["Balance"] = number("Balance", "Balance", 1000.0)
        row["EstimatedSalary"] = number("Estimated salary", "EstimatedSalary", 1000.0)
        row["Card Type"] = choose("Card type", "Card Type")
        row["HasCrCard"] = st.selectbox("Has credit card", [1, 0], format_func=yes)
    with c.container(border=True):
        st.markdown("**Bank relationship**")
        row["Tenure"] = number("Tenure (years)", "Tenure")
        row["NumOfProducts"] = number("Number of products", "NumOfProducts")
        row["IsActiveMember"] = st.selectbox("Active member", [1, 0], format_func=yes)
        row["Satisfaction Score"] = number("Satisfaction score", "Satisfaction Score")
        row["Point Earned"] = number("Points earned", "Point Earned")

    try:
        model = get_model()
        cols = list(model.feature_names_in_)
        score = lambda r: float(model.predict_proba(add_customer_features(pd.DataFrame([r]))[cols])[0, 1])
        prob = score(row)
    except Exception as e:
        st.error(f"Model could not be used: {e}. Check the model file and scikit-learn version.")
        st.stop()

    level, color, action = (("High", PINK, "Schedule personal contact and check service or product complaints before offering incentives.") if prob >= .6 else
                            ("Medium", ORANGE, "Add to monitoring and send relevant communication.") if prob >= .3 else
                            ("Low", GREEN, "Keep standard service; no incentive needed."))
    left, right = st.columns([2, 3])
    with left:
        plot(go.Figure(go.Indicator(mode="gauge+number", value=prob * 100, number={"suffix": "%", "valueformat": ".1f"},
                                    gauge={"axis": {"range": [0, 100]}, "bar": {"color": color}})), "Churn probability", 300)
    with right:
        k = st.columns(2)
        k[0].metric("Risk level", level)
        k[1].metric("Risk-weighted balance", f"{row['Balance'] * prob:,.0f}")
        decide(f"This score is {prob / master.Exited.mean():.1f} times the portfolio average churn ({master.Exited.mean():.1%}).", action)
        derived = add_customer_features(pd.DataFrame([row]))[DERIVED].iloc[0]
        st.caption(f"Calculated automatically: AgeGroup {derived.AgeGroup}, HasZeroBalance {derived.HasZeroBalance}, HasMultipleProducts {derived.HasMultipleProducts}")

    levers = {}
    if not row["IsActiveMember"]:
        levers["Become an active member"] = {"IsActiveMember": 1}
    for n in [1, 2]:
        if n != row["NumOfProducts"]:
            levers[f"Change products to {n}"] = {"NumOfProducts": n}
    result = pd.DataFrame([{"Scenario": k, "Probability (%)": score({**row, **v}) * 100} for k, v in levers.items()])
    result["Change (points)"] = result["Probability (%)"] - prob * 100
    st.markdown("**Action scenarios**")
    st.dataframe(result.sort_values("Change (points)").round(1), hide_index=True, use_container_width=True)
    st.caption("This is the model's response, not a causal effect. Pilot actions before rolling them out.")

    best = result.sort_values("Change (points)").iloc[0]
    insights("Reading the scenarios", [("Strongest lever in the model", f"{best.Scenario}: {best['Change (points)']:+.1f} points.",
             "Test this action with a small pilot and a control group." if best["Change (points)"] < 0 else "None of these lowers the score; explore service quality with the customer instead.")])

elif page == "Simulator":
    a, b = st.columns([1, 2])
    with a.container(border=True):
        t = st.slider("Probability threshold", .05, .90, .30, .05)
        cost = st.number_input("Cost per contact", 0.0, value=10.0)
        value = st.number_input("Value per retained customer", 0.0, value=200.0)
        success = st.slider("Intervention success rate (%)", 0, 100, 25) / 100
    n, tp, prec, rec = at(t)
    net = tp * success * value - n * cost
    with b:
        k = st.columns(2)
        k[0].metric("Customers contacted", f"{n:,}")
        k[1].metric("Churners reached", f"{tp:,}", f"recall {rec:.1%}", delta_color="off")
        k[0].metric("Precision", f"{prec:.1%}")
        k[1].metric("Estimated net value", f"{net:,.0f}")
        ts = np.arange(.05, .91, .05)
        vals = [at(x)[1] * success * value - at(x)[0] * cost for x in ts]
        fig = go.Figure(go.Scatter(x=ts, y=vals, fill="tozeroy", line=dict(color=BLUE, shape="hv", width=3)))
        fig.add_vline(x=t, line_color=ORANGE)
        plot(fig, "Net value by threshold")
    breakeven = cost / (success * value) if success * value > 0 else float("inf")
    i_best = int(np.argmax(vals))
    insights("Interpreting this scenario", [
        ("Return", f"Estimated net value is {net:,.0f} from {n:,} contacts.", "Proceed to a pilot." if net > 0 else "Do not launch as set: cut cost, raise success, or raise the threshold."),
        ("Break-even precision", f"You need {breakeven:.1%} of contacts to be real churners; this threshold gives {prec:.1%}.", "There is a safety margin." if prec > breakeven else "The campaign loses money at this precision."),
        ("Best threshold", f"{ts[i_best]:.2f} gives the highest value ({vals[i_best]:,.0f}).", "Use it if the team can handle the volume; re-check on new data."),
        ("Missed churners", f"{y.sum() - tp:,} churners are not contacted.", "Cover them with low-cost channels if their value justifies it.")])
    td = need("threshold_diagnostics.csv")
    if td is not None:
        plot(go.Figure([go.Scatter(x=td.Threshold, y=td[c], name=c) for c in ["Precision", "Recall", "F1"]]), "Threshold trade-off")
        decide("A low threshold catches more churners but wastes more contacts; a high one does the reverse.",
               "Lower it when contact is cheap (email); raise it when expensive (relationship manager).")
    note("Cost, value and success rate are <b>your assumptions</b> (any unit), not analysis results. A threshold picked on the test set is exploratory.")

elif page == "Model & method":
    m = need("final_test_metrics.csv")
    if m is not None:
        v = dict(zip(m.Metric, m.Value))
        for col, (lab, key) in zip(st.columns(4), [("ROC-AUC", "ROC_AUC"), ("PR-AUC", "PR_AUC_Average_Precision"), ("Brier score", "Brier_Score"), ("Log loss", "Log_Loss")]):
            col.metric(lab, f"{v.get(key, np.nan):.3f}")
    missed, wasted = int(((p < .5) & (y == 1)).sum()), int(((p >= .5) & (y == 0)).sum())
    decide(f"At a 0.50 threshold, {missed:,} churners are missed and {wasted:,} retained customers are flagged.",
           "Set the threshold from the cost of a missed churner against a wasted contact, not 0.50 by default.")
    if m is not None:
        base = y.mean()
        insights("What the model scores mean", [
            ("ROC-AUC", f"{v.get('ROC_AUC', np.nan):.0%} chance a churner is scored above a retained customer.", "Good enough for ranking a queue if it holds on new data."),
            ("PR-AUC", f"{v.get('PR_AUC_Average_Precision', np.nan):.2f} against {base:.2f} for random guessing.", "Judge the model on this, because churners are the minority."),
            ("Brier score", f"{v.get('Brier_Score', np.nan):.3f} against {base * (1 - base):.3f} when everyone gets the average rate. Lower is better.", "Check calibration before using probabilities in financial forecasts."),
            ("Recall at 0.50", f"{1 - missed / max(y.sum(), 1):.0%} of churners are flagged.", "Lower the threshold if losing a customer costs more than a contact.")])
    a, b = st.columns(2)
    with a:
        pr = p >= .5
        cm = [[int(((y == i) & (pr == j)).sum()) for j in (0, 1)] for i in (0, 1)]
        plot(go.Figure(go.Heatmap(z=cm, x=["Predicted retained", "Predicted churn"], y=["Actually retained", "Actually churned"],
                                  text=cm, texttemplate="%{text}", colorscale="Purples", showscale=False)), "Confusion matrix (threshold 0.50)")
    with b:
        q = pd.qcut(p, 10, duplicates="drop")
        c = pred.groupby(q, observed=True)[["Churn_Probability", "Actual_Exited"]].mean()
        fig = go.Figure([go.Scatter(x=c.Churn_Probability, y=c.Actual_Exited, name="Model", line_color=BLUE),
                         go.Scatter(x=[0, 1], y=[0, 1], name="Ideal", line=dict(dash="dot", color="#999"))])
        plot(fig, "Calibration: predicted vs actual")
    cv = need("model_cv_comparison.csv")
    if cv is not None:
        st.subheader("Model comparison (cross-validation)")
        st.dataframe(cv, hide_index=True, use_container_width=True)
    ch = need("model_comparison_chart_data.csv")
    if ch is not None:
        plot(go.Figure([go.Bar(x=ch.Model, y=ch[c], name=n) for c, n in [("roc_auc_mean", "ROC-AUC"), ("pr_auc_mean", "PR-AUC"), ("recall_mean", "Recall")]]), "Metrics across models")
    imp = need("model_feature_importance.csv")
    if imp is not None:
        d = imp.nlargest(10, "Importance").iloc[::-1]
        plot(bars(d.Feature, d.Importance, horizontal=True), "Built-in feature importance")
    for f, t, x in [
        ("confusion_matrix.csv", "Confusion matrix (file)", "Counts of right and wrong decisions, the basis for costing errors."),
        ("selected_model_summary.csv", "Selected model", "The model to pilot, chosen by cross-validation."),
        ("hyperparameter_tuning_results.csv", "Tuning results", "Small gaps between models favour the simpler one."),
        ("all_tuned_models.json", "All model parameters", "For reproducibility and audit."),
        ("model_metadata.json", "Model metadata", "Technical notes for handover to IT."),
        ("final_evaluation_summary.json", "Final evaluation summary", "The baseline for monitoring performance decay."),
        ("model_card.json", "Model card", "Read the limitations before using the model for decisions.")]:
        section(f, t, x)
    for img in sorted((ROOT / "05_Final_Evaluation" / "figures").glob("*.png")):
        with st.expander(img.stem.replace("_", " ").capitalize()):
            st.image(str(img))
    st.markdown("""**Method.** Stratified 80/20 split, preprocessing fitted on training data only, model selected by 5-fold cross-validation (ROC-AUC). The test set was not used for selection.

**Limitations.** `Complain` is excluded because its association with churn is implausibly strong (suspected leakage). The data is cross-sectional, so the time horizon of churn is unknown.""")


if page == "Data & quality":
    decide("Decisions are only as good as the data. Check missing values, duplicates and outliers before trusting scores.",
           "Assign a data owner and rerun these checks on every data refresh.")
    miss, dup = int(master.isna().sum().sum()), int(master.duplicated().sum())
    insights("Data readiness", [
        ("Coverage", f"{len(master):,} customers and {master.shape[1]} fields.", "Enough for portfolio analysis; monitor small segments carefully."),
        ("Completeness", f"{miss:,} missing values and {dup:,} duplicate rows.", "Fit for analysis." if miss + dup == 0 else "Fix these at source before acting on scores."),
        ("Time dimension", "The data is a single snapshot, so it cannot say when a customer will leave.", "Start storing monthly snapshots to support early warning.")])
    tabs = st.tabs(["Business audit", "Exploration", "Model-ready"])
    groups = [
        [("data_dictionary", "Shared definitions for business and technical teams."), ("missing_values_audit", "Columns with many missing values should be fixed at source."),
         ("target_distribution", "Churners are a minority, so accuracy alone misleads."), ("initial_feature_summary", "Initial role of each variable."), ("audit_metadata.json", "Data coverage and columns suspected of leakage.")],
        [("data_quality_summary", "Data types, missing values and variety."), ("target_profile", "The base rate for judging whether a segment is riskier."), ("numeric_summary", "Typical customer value ranges for designing segments."),
         ("feature_summary", "Variables analysed."), ("outlier_audit", "Outliers may be high-value customers; verify before removing."), ("eda_metadata.json", "Statistical methods used.")],
        [("full_customer_features", "Per-customer features for descriptive analysis (first 500 rows)."), ("train_raw", "Data used to train the model."), ("test_raw", "Data used to test the model."),
         ("X_train_processed", "Training input after preprocessing."), ("X_test_processed", "Test input after preprocessing."), ("y_train", "Training labels."), ("y_test", "Test labels."),
         ("feature_schema", "The data contract for scoring new customers."), ("transformed_feature_names", "Column names after encoding."), ("preprocessing_metadata.json", "Splitting and processing rules.")]]
    for tab, items in zip(tabs, groups):
        with tab:
            for n, meaning in items:
                f = n if "." in n else n + ".csv"
                section(f, n.replace(".json", "").replace("_", " "), meaning)
    a, b = load("y_train.csv"), load("y_test.csv")
    if a is not None and b is not None:
        x, z = a.Exited.mean(), b.Exited.mean()
        decide(f"Churn is {x:.1%} in training and {z:.1%} in test data.", "The mix is comparable, so test results are meaningful." if abs(x - z) < .02 else "Review the data split.")
    pre = ROOT / "Models" / "preprocessor.joblib"
    st.caption(f"preprocessor.joblib: {'found' if pre.exists() else 'missing'}. Scoring uses the full pipeline in best_churn_model_cv.joblib.")