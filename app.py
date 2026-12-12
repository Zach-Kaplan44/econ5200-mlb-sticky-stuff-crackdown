import json

import numpy as np
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="The 2021 grip-substance crackdown", layout="wide")


@st.cache_data
def load_results():
    with open("results.json") as f:
        return json.load(f)


r = load_results()
st.title("What did MLB's 2021 grip-substance crackdown cost high-spin-rate pitchers?")
st.markdown("For a front office pricing a pitcher whose fastball spun faster than most before MLB began enforcing "
            "its ban on grip substances: how much of his pre-crackdown record should it discount?")
st.caption(f"{r['design']}. N = {r['n']:,} pitcher-seasons. Estimate: {r['estimand']}.")

# --- The client's scenario ---
st.sidebar.header("Your scenario")
spin_sd = st.sidebar.slider(
    "Pitcher's pre-crackdown spin rate (SDs above the league average)", -2.0, 3.5, 1.0, 0.1,
    help=f"1 SD is about {r['spin_sd_rpm']:.0f} RPM of four-seam spin. 0 is a pitcher with average spin rate.")
role = st.sidebar.radio("Workload", ["Starter", "Reliever", "Custom"])
if role == "Starter":
    bf = r["bf_starter"]
elif role == "Reliever":
    bf = r["bf_reliever"]
else:
    bf = st.sidebar.number_input("Batters faced per season", min_value=50, max_value=1000, value=400, step=10)
threshold = st.sidebar.number_input("Runs per season at which you would reprice him", min_value=0.5,
                                    value=float(r["threshold_runs"]), step=0.5)
price = st.sidebar.number_input("Your price of one win ($ millions)", min_value=0.0, value=8.0, step=0.5)
k_max = float(min(50.0, 0.9 / r["r2_treatment_velocity"]))
k = st.sidebar.slider(
    "Hidden confounder, as a multiple of velocity's strength", 0.0, k_max, 0.0, 0.5,
    help="0 trusts the design. A value of 10 assumes an unobserved factor 10 times as strongly related to both "
         "spin rate and the outcome as pre-crackdown velocity, the strongest observed control, and that it hides "
         "part of the cost, the direction that matters for the decision (Cinelli and Hazlett 2020).")

# --- Arithmetic only: the app fits no model ---
# Sensitivity adjustment (Cinelli and Hazlett 2020): the bias a confounder of this strength could cause, and the
# adjusted standard error. Partial R-squared values are k times velocity's.
r2y = k * r["r2_outcome_velocity"]
r2d = k * r["r2_treatment_velocity"]
dof = r["dof"]
bias = r["se"] * np.sqrt(dof) * np.sqrt(r2y * r2d / (1 - r2d))
se_adj = r["se"] * np.sqrt((1 - r2y) / (1 - r2d)) * np.sqrt(dof / (dof - 1))
per_sd = r["estimate"] + bias                       # confounding assumed to hide part of the cost
per_sd_lo, per_sd_hi = per_sd - 1.96 * se_adj, per_sd + 1.96 * se_adj


def to_runs(xwoba_per_sd, sd=spin_sd):
    """Runs per season for this pitcher: per-SD effect x his spin rate x batters faced / wOBA scale."""
    return xwoba_per_sd * sd * bf / r["woba_scale"]


runs = to_runs(per_sd)
runs_lo, runs_hi = sorted([to_runs(per_sd_lo), to_runs(per_sd_hi)])
wins, wins_lo, wins_hi = (x / r["runs_per_win"] for x in (runs, runs_lo, runs_hi))

if spin_sd < r["spin_rate_min_sd"] or spin_sd > r["spin_rate_max_sd"]:
    st.warning(f"A spin rate of {spin_sd:+.1f} SD is outside the range in the data "
               f"({r['spin_rate_min_sd']:+.1f} to {r['spin_rate_max_sd']:+.1f} SD), so this is an extrapolation.")

st.subheader("Against the status quo: pricing him on his pre-crackdown record")
c1, c2, c3 = st.columns(3)
c1.metric("Cost in runs allowed per season", f"{runs:+.1f}", f"95% CI {runs_lo:+.1f} to {runs_hi:+.1f}",
          delta_color="off")
c2.metric("Cost in wins per season", f"{wins:+.2f}", f"95% CI {wins_lo:+.2f} to {wins_hi:+.2f}", delta_color="off")
c3.metric("Cost in dollars per season", f"${wins * price:+.1f}M",
          f"95% CI ${wins_lo * price:+.1f}M to ${wins_hi * price:+.1f}M", delta_color="off")

if runs_hi < threshold:
    st.success(f"The whole interval sits below your {threshold:g}-run threshold: the data rule out a cost large "
               "enough to reprice this pitcher, so his pre-crackdown record is a fair guide.")
elif runs_lo > threshold:
    st.error(f"The whole interval sits above your {threshold:g}-run threshold: his pre-crackdown record "
             "overstates his value by more than you would accept.")
else:
    st.info(f"The interval includes your {threshold:g}-run threshold: the data cannot rule out a cost large "
            "enough to reprice this pitcher.")

st.markdown(
    f"Pricing a pitcher on his pre-crackdown record assumes the crackdown cost him nothing. For a pitcher "
    f"**{spin_sd:+.1f} SD** from the league-average spin rate, facing **{bf:,}** batters a season, the estimate is "
    f"that he allows **{runs:+.1f} runs** a season more than that record suggests, relative to a pitcher with average "
    f"spin rate (95% CI {runs_lo:+.1f} to {runs_hi:+.1f})"
    + (f", assuming a hidden confounder {k:g} times as strong as velocity." if k > 0 else "."))

# --- The cost across spin rates, for this workload and confounder ---
grid = np.linspace(-2, 3.5, 111)
mid, lo_line, hi_line = to_runs(per_sd, grid), to_runs(per_sd_lo, grid), to_runs(per_sd_hi, grid)
low_band, high_band = np.minimum(lo_line, hi_line), np.maximum(lo_line, hi_line)
fig = go.Figure()
fig.add_vrect(x0=r["spin_rate_min_sd"], x1=r["spin_rate_max_sd"], fillcolor="rgba(120,120,120,0.08)", line_width=0,
              annotation_text="range in the data", annotation_position="top left")
fig.add_trace(go.Scatter(x=grid, y=high_band, mode="lines", line=dict(width=0), showlegend=False))
fig.add_trace(go.Scatter(x=grid, y=low_band, mode="lines", line=dict(width=0), fill="tonexty",
                         fillcolor="rgba(46,109,180,0.2)", name="95% CI"))
fig.add_trace(go.Scatter(x=grid, y=mid, mode="lines", line=dict(color="#2E6DB4"), name="Estimated cost"))
fig.add_hline(y=threshold, line_dash="dash", line_color="#b03a2e", annotation_text="your threshold")
fig.add_hline(y=0, line_dash="dot", line_color="grey", annotation_text="status quo: no cost")
fig.add_vline(x=spin_sd, line_dash="dash", line_color="black")
fig.update_layout(xaxis_title="Pre-crackdown spin rate (SDs above the league average)",
                  yaxis_title="Cost in runs allowed per season", template="plotly_white")
st.plotly_chart(fig, use_container_width=True)

st.caption(
    "The interval is the 95% confidence interval of the difference-in-differences estimate, with standard errors "
    "clustered by pitcher; it reflects sampling uncertainty, and the confounder control widens and shifts it for "
    "hidden bias. The cost is assumed to grow in a straight line with spin rate; estimates by fifths of spin rate "
    f"were too noisy to confirm or reject that. Robustness values: {r['robustness_value_zero']:.1%} of the remaining "
    f"variance to bring the estimate to zero, {r['robustness_value_threshold']:.1%} to hide a "
    f"{r['threshold_runs']:g}-run effect.")
