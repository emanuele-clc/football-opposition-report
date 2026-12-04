"""Proposal C: unusual matches (exploratory, docs/protocol_atypical.md).

For each team-match of a subject (from its 6th match), the residuals of the 12 core statements against the forecast G of
proposal B (team + opponent's style group + venue, earlier matches only), weighted by sqrt(denominator).
First half of the season: robust location and covariance (Minimum Covariance Determinant).
Second half: squared robust Mahalanobis distance d2; flagged if d2 > chi-square 99% with 12 degrees of freedom.
Checked against facts the method never sees: sending-off in the first 45', goal in the first 15', final margin >= 3.
Isolation Forest as a second method.

Usage (from the repo root; data_dir = folder with data_info/ and ev/, work_dir = the grade extraction):
    python -X utf8 src/analysis/exploratory_atypical.py <data_dir> <work_dir> [--dev]
--dev: the 9 development teams, only to check the code (results/..._dev.json)."""

import sys, os, json, time
import numpy as np, pandas as pd
from scipy.stats import chi2
from sklearn.covariance import MinCovDet
from sklearn.ensemble import IsolationForest

ARGV = sys.argv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evidence_grade as E  # noqa: E402  (also puts src/report on the path)
import exploratory_opponent_model as B  # noqa: E402

sys.argv = ARGV
from forecast_opponent import home_of_statsbomb  # noqa: E402
from minutes import match_minutes, elapsed_fn  # noqa: E402

PROTOCOL = "docs/protocol_atypical.md"
SCRIPT = "src/analysis/exploratory_atypical.py"
OUT = os.path.join(E.REPO, "results", "exploratory_atypical.json")
CORE = ["S01", "S02", "S03", "R09", "R10", "R12", "P15", "D25", "D26", "A29", "A30", "A31"]
SEED = 2031
LEVEL = 0.99
EARLY_RED = 45 * 60
EARLY_GOAL = 15 * 60
BIG_MARGIN = 3
RATIO_MIN = 2.0
OVERLAP_MIN = 0.5
MARKERS = ["early_red", "early_goal", "big_margin"]


def residual_table(TEAMS, subjects, home, log):
    """One row per subject team-match with a forecast of S01: team, date, half, and e_<statement> for the 12 statements."""
    styles = {lg: B.Styles(TEAMS, lg, home) for lg in E.LEAGUES.values()}
    base, empty = None, {}
    for c in CORE:
        fr = B.rows_for(TEAMS, subjects, home, c, styles, log)
        fr = fr.assign(**{f"e_{c}": (fr.y - fr.G) * np.sqrt(fr.w)})[["team", "date", "half", "home", f"e_{c}"]]
        if base is None:
            base = fr  # S01 first: every team-match with a known opponent from the 6th match on
        else:
            base = base.merge(fr[["team", "date", f"e_{c}"]], on=["team", "date"], how="left")
        empty[c] = int(base[f"e_{c}"].isna().sum())
        base[f"e_{c}"] = base[f"e_{c}"].fillna(0.0)
    return base, empty


def markers_of(TEAMS, data_dir, rows):
    """Opponent and the three validation markers of each team-match, from the events."""
    out = []
    for r in rows.itertuples():
        R = TEAMS[r.team]
        m = R["ids"][R["dates"].index(r.date)]
        ev = E._load(open(os.path.join(data_dir, "ev", f"{m}.json"), encoding="utf-8"))
        elapsed, _ = elapsed_fn(ev)
        names = {e["team"]["name"] for e in ev}
        opp = next((n for n in names if n != r.team), None)
        goals = []  # (team credited, elapsed seconds)
        for e in ev:
            if e.get("period") not in (1, 2, 3, 4):
                continue
            t = e["type"]["name"]
            if t == "Shot" and e["shot"]["outcome"]["name"] == "Goal":
                goals.append((e["team"]["name"], elapsed(e)))
            elif t == "Own Goal For":
                goals.append((e["team"]["name"], elapsed(e)))
        reds = match_minutes(ev, r.team)["reds"]
        mine = sum(g[0] == r.team for g in goals)
        out.append({"m": m, "opponent": opp, "score": f"{mine}-{len(goals) - mine}",
                    "early_red": any(x["t"] < EARLY_RED for x in reds),
                    "early_goal": any(t < EARLY_GOAL for _, t in goals),
                    "big_margin": abs(2 * mine - len(goals)) >= BIG_MARGIN})
    return pd.DataFrame(out, index=rows.index)


def ratio_test(test, flag, marker):
    """Flagged share with the marker / flagged share in the reference (no marker); bootstrap over teams."""
    ref = ~test[MARKERS].any(axis=1)
    n_m, n_r = int(test[marker].sum()), int(ref.sum())
    s_m = float((flag & test[marker]).sum() / n_m) if n_m else float("nan")
    s_r = float((flag & ref).sum() / n_r) if n_r else float("nan")
    point = s_m / s_r if n_m and n_r and s_r > 0 else float("nan")
    teams = test.team.unique()
    by_team = {t: (test[test.team == t], flag[test.team == t]) for t in teams}
    rng = np.random.default_rng(SEED)
    boot = []
    for _ in range(2000):
        pick = rng.choice(teams, len(teams), replace=True)
        T = pd.concat([by_team[t][0] for t in pick]).reset_index(drop=True)
        fT = pd.concat([by_team[t][1] for t in pick]).reset_index(drop=True)
        rf = ~T[MARKERS].any(axis=1)
        nm, nr = T[marker].sum(), rf.sum()
        if nm == 0 or nr == 0:
            continue
        sm, sr = (fT & T[marker]).sum() / nm, (fT & rf).sum() / nr
        boot.append(np.inf if sr == 0 and sm > 0 else (np.nan if sr == 0 else sm / sr))
    boot = np.array([b for b in boot if not np.isnan(b)])
    ci = [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))] if len(boot) else [float("nan")] * 2
    detected = bool(point == point and point >= RATIO_MIN and ci[0] > 1)
    return {"n_with_marker": n_m, "n_reference": n_r, "flagged_share_with_marker": s_m, "flagged_share_reference": s_r,
            "ratio": point, "ci": ci, "detected": detected}


def main(data_dir, work, dev=False):
    out = OUT.replace(".json", "_dev.json") if dev else OUT
    if not dev:
        E.guard(OUT, [PROTOCOL, SCRIPT, "src/analysis/exploratory_opponent_model.py", "src/analysis/forecast_opponent.py",
                      "src/analysis/evidence_grade.py", "src/report/minutes.py"])
    elif os.path.exists(out):
        sys.exit(f"{out} already exists")
    TEAMS = E.load_teams(work)
    E.drop_missing(TEAMS, data_dir)
    subjects = [t for t in TEAMS if (t in E.DEV) == dev and t not in E.EXCLUDED]
    if len(TEAMS) != 80 or len(subjects) != (9 if dev else 70):
        sys.exit("expected 80 extracted teams and 70 subjects")
    home = home_of_statsbomb(E.REPO)
    t0 = time.time()
    log = lambda s: print(f"[{time.time() - t0:6.0f}s] {s}", flush=True)  # noqa: E731

    rows, empty = residual_table(TEAMS, subjects, home, log)
    rows = rows.join(markers_of(TEAMS, data_dir, rows))
    cols = [f"e_{c}" for c in CORE]
    train, test = rows[rows.half == "first"], rows[rows.half == "second"].copy()
    log(f"team-matches: first half {len(train)}, second half {len(test)}")

    mcd = MinCovDet(random_state=SEED).fit(train[cols].values)
    test["d2"] = mcd.mahalanobis(test[cols].values)
    d2_train = mcd.mahalanobis(train[cols].values)
    thr = {"chi_square_99": float(chi2.ppf(LEVEL, len(CORE))), "first_half_p99": float(np.quantile(d2_train, LEVEL))}
    flags = {k: test.d2 > v for k, v in thr.items()}
    flag = flags["chi_square_99"]

    validation = {k: {mk: ratio_test(test, f, mk) for mk in MARKERS} for k, f in flags.items()}
    v = validation["chi_square_99"]
    q1 = ("the method finds matches that are really unusual" if v["early_red"]["detected"]
          else "the method does not see the most obvious unusual matches")

    iso = IsolationForest(n_estimators=500, random_state=SEED).fit(train[cols].values)
    test["iso"] = -iso.score_samples(test[cols].values)  # higher = more unusual
    n_flag = int(flag.sum())
    top_iso = set(test.sort_values("iso", ascending=False).index[:n_flag])
    overlap = len(top_iso & set(test.index[flag])) / n_flag if n_flag else float("nan")
    q3 = "same matches" if n_flag and overlap >= OVERLAP_MIN else "the two methods disagree"

    scale = np.sqrt(np.diag(mcd.covariance_))
    z = (test[cols].values - mcd.location_) / scale
    flagged = []
    for j, (ix, r) in enumerate(test.iterrows()):
        if not flag.loc[ix]:
            continue
        top = np.argsort(-np.abs(z[j]))[:3]
        flagged.append({"team": r.team, "date": str(r.date), "opponent": r.opponent, "venue": "home" if r.home > 0 else "away",
                        "score": r.score, "d2": float(r.d2), "markers": [mk for mk in MARKERS if r[mk]],
                        "top_statements": [{"statement": CORE[i], "z": float(z[j][i])} for i in top]})
    flagged.sort(key=lambda x: -x["d2"])

    summary = {
        "protocol": PROTOCOL, "exploratory": True, "development_run": dev, "n_teams": len(subjects), "statements": CORE,
        "team_matches": {"first_half": int(len(train)), "second_half": int(len(test))},
        "empty_cells_set_to_zero": empty,
        "mcd": {"location": dict(zip(CORE, map(float, mcd.location_))), "scale": dict(zip(CORE, map(float, scale)))},
        "thresholds": thr,
        "flagged_share": {k: float(f.mean()) for k, f in flags.items()}, "nominal_share": 1 - LEVEL,
        "markers_in_second_half": {mk: int(test[mk].sum()) for mk in MARKERS},
        "validation": validation,
        "Q1_reading": q1,
        "Q2_detected": {mk: v[mk]["detected"] for mk in ("early_goal", "big_margin")},
        "Q3": {"n_flagged": n_flag, "overlap": overlap, "reading": q3},
        "flagged_matches": flagged,
    }
    json.dump(summary, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)
    log(f"flagged {n_flag} of {len(test)} ({flag.mean():.1%}) | early red ratio {v['early_red']['ratio']:.2f} "
        f"{v['early_red']['ci']} | Q1: {q1} | Q3 overlap {overlap:.2f} -> {out}")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 2:
        sys.exit(__doc__)
    main(*a, dev="--dev" in sys.argv)
