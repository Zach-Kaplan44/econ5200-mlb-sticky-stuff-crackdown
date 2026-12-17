# econ5200-mlb-sticky-stuff-crackdown

Did MLB's 2021 crackdown on grip substances raise the runs allowed by high-spin pitchers?
An ECON 5200 causal analysis for a front office pricing high-spin pitchers in the 2022–23 offseason.

## Summary

- **Design:** difference-in-differences with continuous exposure, on a pitcher-season panel for 2017–2022
  (619 pitchers). Exposure is each pitcher's 2019–20 four-seam spin rate as a within-season z-score.
- **Finding:** +0.0013 xwOBA allowed per SD of spin rate, about +0.7 runs a season for a starter facing
  610 batters (95% CI −1.9 to +3.2), against a pre-set repricing threshold of 5 runs.
- **Key assumption:** without the crackdown, pitchers' runs allowed would have moved the same way regardless
  of their pre-crackdown spin rate.

## Streamlit App
Streamlit app URL: https://econ5200-mlb-sticky-stuff-crackdown.streamlit.app/

## Video Presentation
5-Minute brief: https://youtu.be/5BbTMdqcdyI

## Adversarial Q&A
Questions and defenses are documented in the [Issues tab](../../issues).

## Repository contents

- `notebooks/Full_Sticky_Notebook.ipynb`: the full analysis, from data cleaning to the estimates,
  robustness checks, sensitivity bound and `results.json`
- `src/analysis.py`: the analysis module (treatment-column builders, the two-way fixed-effects regression,
  conversion to runs, estimate summaries and the event-study table), imported by the notebook
- `app.py`: the Streamlit dashboard, which reads `results.json` and fits no model
- `results.json`: the estimates and constants the dashboard uses, written by the notebook
- `requirements.txt`: the packages needed to run the notebook and the dashboard
- `data/`: the Baseball Savant files the notebook loads

## Data

- Baseball Savant custom leaderboard: pitcher-seasons 2017–2022, minimum 1 inning pitched
  (`data/pitcher_data.csv`)
- Baseball Savant Statcast Search: 2021 regular season split at the crackdown, April 1–May 31 and
  June 21–October 3 (`data/2021_early_all.csv`, `data/2021_late_all.csv`, `data/2021_early_by_pitch.csv`,
  `data/2021_late_by_pitch.csv`)
- FanGraphs Guts!: 2022 wOBA scale and runs per win

## Reproducing the results

```
git clone https://github.com/Zach-Kaplan44/econ5200-mlb-sticky-stuff-crackdown.git
cd econ5200-mlb-sticky-stuff-crackdown
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebooks/Full_Sticky_Notebook.ipynb
```

This runs the notebook from top to bottom and writes `results.json` to `notebooks/`;
the copy the dashboard reads is at the top level of the repository.
