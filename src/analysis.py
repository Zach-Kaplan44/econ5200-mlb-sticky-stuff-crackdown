"""Helper functions for project on MLB's 2021 grip-substance crackdown.

The design is a difference-in-differences with continuous exposure: every pitcher was
treated on June 21, 2021, and exposure (2019-20 four-seam spin z-score) measures how much
each stood to lose. All estimates are weighted by batters faced, with pitcher and year
fixed effects and standard errors clustered by pitcher.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

# FanGraphs Guts! page (https://www.fangraphs.com/tools/guts), 2022 season
WOBA_SCALE = 1.259      # converts a change in xwOBA into runs per batter faced
RUNS_PER_WIN = 9.524    # converts runs into wins

def to_runs(xwoba_change, bf, scale = WOBA_SCALE):
  """Converts a change in xwOBA allowed into runs per season for a pitcher facing bf batters"""
  return xwoba_change * bf/scale

def weighted_mean(data, value, weight, group_cols):
  """Mean of value within each group of group_cols, weighted by weight. Rows missing a value are skipped."""
  d = data.dropna(subset=[value]).copy()
  d["value_x_weight"] = d[value] * d[weight]
  sums = d.groupby(group_cols)[["value_x_weight", weight]].sum()
  return sums["value_x_weight"] / sums[weight]

def exposure_col(period):
  """Column name for exposure in one period. exp_2022 for a season, exp_2021_5 for a partial season."""
  p = float(period)
  label = str(int(p)) if p.is_integer() else str(p).replace(".", "_")
  return f"exp_{label}"

def add_exposure_by_year(data, periods, var="exposure", time="year"):
  """Adds one column per period, exposure in that period, 0 otherwise.
  Leave the reference period out of periods. time is the column holding the period.
  "year" for seasons, or "period" once 2021 is split. Returns new data and column names
  """
  out = data.copy()
  cols = []
  for p in periods:
    col = exposure_col(p)
    out[col] = out[var] * (out[time] == p)
    cols.append(col)
  return out, cols

def add_exposure_post(data, post_periods, name="exp_post", var="exposure", time="year"):
  """Add one column: exposure in any of post_periods, 0 otherwise. For the pooled DiD and placebos."""
  out = data.copy()
  out[name] = out[var] * out[time].isin(post_periods)
  return out, [name]

def fit_twfe(data, treatment_cols, control_cols=(), outcome="xwoba", weight="pa", unit="player_id", time="year", cluster=True):
  """Weighted regression of the outcome on the treatment columns, any controls, plus unit and time fixed effects,
  weighted by weight, with SE clustered by unit.

  Cluster=False gives ordinary iid SEs
  """
  cols = [*treatment_cols, *control_cols]
  d = data.dropna(subset=[outcome, weight, *cols]).copy()
  formula = f"{outcome} ~ {'+'.join(cols)} + C({unit}) + C({time})"
  model = smf.wls(formula, data=d, weights=d[weight])
  if not cluster:
    return model.fit()
  return model.fit(cov_type="cluster", cov_kwds={"groups": d[unit]})

def summarize(result, coef, bf=None, label=None):
  """One coefficient as a dictionary containing estimate, SE, 95% CI and N, plus the same in runs format if bf is given."""
  est = float(result.params[coef])
  se = float(result.bse[coef])
  lo, hi = (float(v) for v in result.conf_int().loc[coef])
  out = {"label": label or coef, "estimate": est, "se": se,
         "ci_low": lo, "ci_high": hi, "n_obs": int(result.nobs)}
  if bf is not None:
    out.update({"runs": to_runs(est, bf), "runs_low": to_runs(lo, bf), "runs_high": to_runs(hi, bf)})
  return out

def event_table(result, periods, ref_period = 2019):
  """Event-study coefficients by period, with reference period set to 0, for plotting."""
  rows = [{"period": ref_period, "estimate": 0.0, "ci_low": 0.0, "ci_high": 0.0}]
  for p in periods:
    s = summarize(result, exposure_col(p))
    rows.append({"period": p, "estimate": s["estimate"], "ci_low": s["ci_low"], "ci_high": s["ci_high"]})
  return pd.DataFrame(rows).sort_values("period").set_index("period")

def cluster_se_ratio(fit_iid, fit_clustered, param):
  """How many times larger the clustered SE is than the iid one."""
  return float(fit_clustered.bse[param] / fit_iid.bse[param])
