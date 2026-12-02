# Which duels decide matches? Expected Duel Win and Expected Ball Recovery

**FAI Datathon 2026 · U17 Men's and Women's World Cup 2025 · StatsBomb event data**

Team **Post Event P Values**: Darren McCann, Morgan Dunne, Darren Sweeney

The datathon asked which contested moments make a real difference to performance. Raw duel statistics can't answer that, because duels differ hugely in difficulty and in where they happen. This project builds the adjustments needed to compare duels fairly, then measures what winning (or losing) each kind of duel is actually worth:

1. **Expected Duel Win (xDW):** the probability a typical U17 player wins a duel, given the situation.
2. **Value of winning:** the xG difference that winning a duel makes, comparing like-for-like situations to remove confounding.
3. **Expected Ball Recovery:** how often a team wins the ball back within 5 seconds of losing a duel, against what's expected for that duel type and location. Teams are ranked with empirical-Bayes shrinkage.

![Expected recovery rate after a lost duel, by duel type, situation and pitch zone](reports/figures/expected_recovery_rates_men.png)

---

## Key findings

**The decisive duels are aerials in either box and take-ons in the attacking third.** Each is worth about 0.035–0.045 xG to the team that wins it, three to ten times more than most other duels, for boys and girls alike. Together they hold about 60–65% of all the xG at stake in duels.

| Duel (U17 men) | Value of winning, xG in next 15 s | 90% interval |
|---|---|---|
| Take-on, attacking third | 0.043 | 0.037 – 0.050 |
| Aerial, defensive third | 0.043 | 0.035 – 0.051 |
| Aerial, attacking third | 0.041 | 0.034 – 0.049 |
| Aerial, middle third | ≈ 0.010 | |

They earn that value in different ways. A won defensive aerial mostly **prevents** an opponent shot; a won attacking aerial or take-on mostly **creates** one. Midfield aerials are the most common duel in the boys' game but barely change the outcome.

**Most of what makes an aerial winnable is the situation, not the player.** A context-only model (possession, delivery type, zone, position) gets about three quarters of the way to StatsBomb's own aerial win probability, which also uses player information.

**Winning the ball back quickly is mostly about where and how you lose it.** Across 6,266 lost duels, teams recovered the ball within 5 s about a third of the time. Expected rates range from under 10% after a lost tackle in your own wide areas to over 55% after a central aerial.

**After adjusting for that, few teams are clearly different from average.** The true spread between teams (about 4.4 recoveries per 100 lost duels) is roughly the same size as the noise in 3–8 matches (about 4.0), so shrinkage matters:

| Team | Rank (of 48) | Recoveries above expected per 100 lost duels (shrunk) | 90% range | Verdict |
|---|---|---|---|---|
| Portugal (winners) | 3 | +4.4 | +0.2 to +8.6 | Clearly above average |
| Austria (runners-up) | 12 | +2.5 | −1.4 to +6.3 | Not distinguishable |
| Republic of Ireland | 28 | −0.7 | −5.2 to +3.9 | Not distinguishable |

![Team rankings: recoveries above expected](reports/figures/recovery_rankings_men.png)

---

## Method

### 1. Duel table
Every aerial, tackle, take-on and 50/50 is extracted from the event stream (20,501 duel rows: 104 men's and 52 women's matches), with its context: third and channel, which side had the ball, how the ball arrived (cross, goal kick, long ball, set piece...), position group, score state and match minute. Coordinates are converted from StatsBomb's 120 × 80 grid to metres.

### 2. Expected Duel Win (xDW)
- **Leakage checks before modelling.** Every aerial has a winner row and a loser row, so any feature shared by both sides must show exactly 50%, and any that differs must differ for a football reason. `under_pressure` failed this check (it's flagged on every duel in this data) and was dropped. StatsBomb's `possession_team` was avoided because it's assigned after the fact and leaks the result.
- **Model:** regularised logistic regression with features crossed by duel type, compared with a baseline (win rate per duel type) and gradient boosting.
- **Validation:** cross-validation **grouped by match**, so the model is always scored on matches it never saw. Duels in the same match share players, conditions and linked aerial rows.

| Model (unseen matches) | Log loss | Brier | AUC |
|---|---|---|---|
| Baseline | 0.685 | 0.246 | 0.551 |
| **Logistic regression (chosen)** | **0.668** | **0.238** | **0.621** |
| Gradient boosting | 0.669 | 0.238 | 0.617 |

Gradient boosting added nothing, so the simpler, interpretable model was kept. Calibration is close: the largest gap between predicted and observed win rate in any probability bin is 1.3 points for boys and 3.6 for girls. For 50/50s the model did worse than the baseline on unseen matches, so xDW for 50/50s is simply the average win rate. Context can't predict a scramble.

### 3. Value of winning: matched comparison
A naive won-vs-lost comparison is confounded: the defending side wins most aerials and is usually near its own goal, where the opponent's shots come from. So won and lost duels are compared only within the same stratum, using **coarsened exact matching** on duel type, third, channel, possession, delivery and **xDW band**. The xDW band means easy duels are compared with easy duels.

- **Outcome:** net xG in the next 15 seconds (own xG minus opponent xG), plus next-ball possession, final-third entry and shots for and against.
- **Uncertainty:** 1,000 bootstrap resamples of **whole matches** (90% intervals).
- **Robustness:** dropping delivery or adding position group barely changes the ranking of duels (rank correlations 0.98 and 0.94).

### 4. Expected Ball Recovery
- **Recovery** = the losing team's first *controlled* possession after the duel (completed receipt, successful recovery, won interception, carry, open-play pass or shot). If a restart comes first, the ball went dead and there is no recovery.
- **Situation** separates *lost the ball* (your team had it) from *failed to win it* (the opponent had it). After your own header the second ball is usually still loose near your attack; after a defending header the opponent has numbers around it.
- **Expected rate** = the tournament-wide 5-second recovery rate for the same duel type × situation × third × wide/central cell.
- **Team ranking:** recoveries above expected (RAE) per 100 lost duels, shrunk with **empirical Bayes**. The between-team variance τ² is estimated from all teams, and each team is pulled towards zero by τ² / (τ² + SE²). A team is called above or below average only when its 90% range excludes zero.

---

## Limitations

- **Event data only.** It can't show how many players were close enough to counter-press, or the positions of off-ball players. Tracking data would sharpen both the duel difficulty model and the recovery analysis.
- **Small samples per team.** Teams played 3–8 matches, so team and match-level results are descriptive. That is why the rankings are shrunk and shown with intervals.
- **No adjustment for opposition strength.** A team that faced weaker opponents will look better.
- **Expected rates come from the same tournament** used to evaluate teams, and some cells are small (greyed out in the figure).
- **Definitions are choices:** the 5-second window, treating restarts as no recovery, and the 15-second xG window. They are stated explicitly so they can be challenged.
- **Multiple comparisons.** The boys-vs-girls comparison tests 12 combinations at the 90% level, so about one "clear difference" is expected by chance.

---

## Repository structure

```
├── notebooks/
│   ├── recovery_after_lost_duels_u17_men.ipynb   # Expected Ball Recovery (final submission analysis)
│   └── testing/
│       ├── step1_duel_table_u17.ipynb            # 1. duel extraction and context features
│       ├── step2_xdw_model_u17.ipynb             # 2. Expected Duel Win model
│       ├── step2_analysis.ipynb                  #    exploration
│       └── step3_matched_comparison_u17.ipynb    # 3. value of winning, matched comparison
├── src/
│   ├── features/step1_core.py    # duel classification, pitch zones, pre-duel context
│   ├── features/step3_core.py    # coarsened exact matching + match-level bootstrap
│   └── visualization/plot_settings.py
├── data/
│   ├── raw/          # challenge data: not included (see below)
│   └── processed/    # summary tables: expected recovery rates, team rankings
└── reports/figures/  # recovery lookup, team rankings, Ireland and Portugal breakdowns
```

## Running it

The raw event data was provided to datathon participants and is **not included** in this repository. To rerun:

1. Place `u17_world_cup_2025_events.csv` and `u17_world_cup_2025_matches.csv` in `data/raw/`.
2. Install dependencies: `pip install pandas numpy scikit-learn matplotlib`
3. Run the step notebooks in order (1 → 2 → 3), then `recovery_after_lost_duels_u17_men.ipynb`. Tables are written to `data/processed/` and figures to `reports/figures/`.

## Tools

Python · pandas · NumPy · scikit-learn · matplotlib · StatsBomb event data
