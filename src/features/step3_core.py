import numpy as np, pandas as pd

OUTCOMES = ["net_xg_15s", "next_ball_own", "own_final_third", "own_shot_15s", "opp_shot_15s"]
MATCH_ON = ["duel_type", "third", "channel", "in_possession", "delivery"]

def add_xdw_band(df, n_bands=4):
    df = df.copy()
    df["xdw_band"] = 0
    for t, g in df.groupby("duel_type"):
        if g.xdw.nunique() > n_bands:
            df.loc[g.index, "xdw_band"] = pd.qcut(g.xdw.rank(method="first"), n_bands, labels=False).values
    return df

def matched_effect(df, outcomes=OUTCOMES, strata=MATCH_ON + ["xdw_band"], n_boot=1000, seed=0):
    """Effect of winning vs losing within strata, weighted by stratum size, with match bootstrap.
    Returns dict outcome -> (estimate, lo90, hi90, naive), plus coverage."""
    rng = np.random.default_rng(seed)
    d = df.copy()
    d["cell"] = d[strata].astype(str).agg("|".join, axis=1)
    cells = d.cell.unique(); ci = {c: i for i, c in enumerate(cells)}
    matches = d.match_id.unique(); mi = {m: i for i, m in enumerate(matches)}
    nm, nc = len(matches), len(cells)
    r = d.match_id.map(mi).values; c = d.cell.map(ci).values; w = d.won.values
    out = {}
    def est(S1, S0, N1, N0):
        ok = (N1 > 0) & (N0 > 0)
        wt = (N1 + N0) * ok
        return ((S1 / np.where(N1 > 0, N1, 1) - S0 / np.where(N0 > 0, N0, 1)) * wt).sum(-1) / wt.sum(-1)
    N1 = np.zeros((nm, nc)); N0 = np.zeros((nm, nc))
    np.add.at(N1, (r[w == 1], c[w == 1]), 1); np.add.at(N0, (r[w == 0], c[w == 0]), 1)
    B = rng.multinomial(nm, np.full(nm, 1 / nm), size=n_boot)  # bootstrap match weights
    tot1, tot0 = N1.sum(0), N0.sum(0)
    out["coverage"] = float(((tot1 > 0) & (tot0 > 0))[c].mean())
    for o in outcomes:
        y = d[o].values.astype(float)
        valid = ~np.isnan(y); yv = np.nan_to_num(y)
        S1 = np.zeros((nm, nc)); S0 = np.zeros((nm, nc)); n1 = np.zeros((nm, nc)); n0 = np.zeros((nm, nc))
        m1 = (w == 1) & valid; m0 = (w == 0) & valid
        np.add.at(S1, (r[m1], c[m1]), yv[m1]); np.add.at(S0, (r[m0], c[m0]), yv[m0])
        np.add.at(n1, (r[m1], c[m1]), 1); np.add.at(n0, (r[m0], c[m0]), 1)
        point = est(S1.sum(0), S0.sum(0), n1.sum(0), n0.sum(0))
        boots = est(B @ S1, B @ S0, B @ n1, B @ n0)
        naive = yv[m1].mean() - yv[m0].mean()
        out[o] = (point, np.nanpercentile(boots, 5), np.nanpercentile(boots, 95), naive, boots)
    return out

def effects_table(df, by, outcomes=OUTCOMES, **kw):
    rows, boots = [], {}
    for key, g in df.groupby(by):
        key = key if isinstance(key, tuple) else (key,)
        e = matched_effect(g, outcomes, **kw)
        row = dict(zip(by, key)); row["duels"] = len(g); row["matches"] = g.match_id.nunique(); row["coverage"] = e["coverage"]
        for o in outcomes:
            p, lo, hi, nv, b = e[o]
            row[o] = p; row[o + "_lo"] = lo; row[o + "_hi"] = hi; row[o + "_naive"] = nv
            boots[key + (o,)] = b
        rows.append(row)
    return pd.DataFrame(rows), boots
