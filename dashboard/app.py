from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
from dash import Dash, dash_table, dcc, html

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_attribution_outputs import main as build_outputs

SUMMARY_PATH = ROOT / "data" / "processed" / "channel_attribution_summary.csv"
RECOMMENDATION_PATH = ROOT / "data" / "processed" / "budget_reallocation_recommendation.csv"

if not SUMMARY_PATH.exists() or not RECOMMENDATION_PATH.exists():
    build_outputs()

summary = pd.read_csv(SUMMARY_PATH)
recommendation = pd.read_csv(RECOMMENDATION_PATH)

conversion_long = summary.melt(
    id_vars="channel",
    value_vars=["last_click_conversions", "linear_conversions"],
    var_name="attribution_model",
    value_name="credited_conversions",
)
conversion_long["attribution_model"] = conversion_long["attribution_model"].map({
    "last_click_conversions": "Last-click",
    "linear_conversions": "Linear multi-touch",
})

revenue_long = summary.melt(
    id_vars="channel",
    value_vars=["spend", "last_click_revenue", "linear_revenue"],
    var_name="metric",
    value_name="amount",
)
revenue_long["metric"] = revenue_long["metric"].map({
    "spend": "Spend",
    "last_click_revenue": "Revenue - last-click",
    "linear_revenue": "Revenue - linear",
})

app = Dash(__name__)
app.title = "Marketing Attribution Optimizer"

app.layout = html.Div(
    style={"fontFamily": "Arial", "margin": "28px", "backgroundColor": "#fafafa"},
    children=[
        html.H1("Marketing Attribution & Ad Spend Optimizer"),
        html.P("Compares last-click and linear multi-touch attribution, then recommends a simple budget shift."),
        html.Div([
            html.Div([html.H3("Total spend"), html.H2(f"GBP {summary['spend'].sum():,.0f}")]),
            html.Div([html.H3("Last-click revenue"), html.H2(f"GBP {summary['last_click_revenue'].sum():,.0f}")]),
            html.Div([html.H3("Linear revenue"), html.H2(f"GBP {summary['linear_revenue'].sum():,.0f}")]),
            html.Div([html.H3("Projected lift"), html.H2(f"GBP {recommendation.loc[0, 'projected_revenue_lift']:,.0f}")]),
        ], style={"display": "grid", "gridTemplateColumns": "repeat(4, 1fr)", "gap": "16px"}),
        dcc.Graph(figure=px.bar(conversion_long, x="channel", y="credited_conversions", color="attribution_model", barmode="group", title="Credited conversions by channel")),
        dcc.Graph(figure=px.bar(revenue_long, x="channel", y="amount", color="metric", barmode="group", title="Spend vs attributed revenue by channel")),
        html.H2("Budget Reallocation Recommendation"),
        dash_table.DataTable(
            data=recommendation.to_dict("records"),
            columns=[{"name": col.replace("_", " ").title(), "id": col} for col in recommendation.columns],
            style_table={"overflowX": "auto"},
            style_cell={"padding": "8px", "textAlign": "left"},
            style_header={"fontWeight": "bold", "backgroundColor": "#e8eef7"},
        ),
        html.H2("Channel Summary"),
        dash_table.DataTable(
            data=summary.round(2).to_dict("records"),
            columns=[{"name": col.replace("_", " ").title(), "id": col} for col in summary.columns],
            style_table={"overflowX": "auto"},
            style_cell={"padding": "8px", "textAlign": "left"},
            style_header={"fontWeight": "bold", "backgroundColor": "#e8eef7"},
        ),
    ],
)

if __name__ == "__main__":
    app.run(debug=True)
