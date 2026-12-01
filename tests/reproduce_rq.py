"""Runs RQ1, RQ2 and the exploratory runs of November again in a clean clone and checks the results are the same as in results/.
It never writes in results/ of this repo. Takes about 1-2 hours and a lot of memory: close other programs.
Exit code 0 if everything is the same (numbers compared up to 1e-9: the random forest importances change at the 16th decimal).

Usage:  python -X utf8 tests/reproduce_rq.py <sb_data_dir with data_info/ and ev/> <wyscout_dir> <work_dir>
Example: python -X utf8 tests/reproduce_rq.py . C:/Users/ecole/wyscout_generic C:/Users/ecole/repro_rq"""

import json, os, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
data, wy, work = (os.path.abspath(a) for a in sys.argv[1:4])
clone = os.path.join(work, "clone")
sb_w, wy_w = os.path.join(work, "sb"), os.path.join(work, "wy")
if os.path.exists(clone):
    sys.exit(f"{clone} already exists: use an empty work_dir")
os.makedirs(sb_w); os.makedirs(wy_w)
subprocess.run(["git", "clone", "-q", root, clone], check=True)

FILES = ["evidence_grade", "evidence_grade_corrected", "evidence_grade_wyscout", "opponent_forecast_statsbomb",
         "opponent_forecast_wyscout", "exploratory_trust_n", "exploratory_redundancy", "exploratory_red_cards",
         "exploratory_opponent_model", "exploratory_opponent_model_wyscout"]
for f in FILES:  # the scripts refuse to run if their result file exists
    os.remove(os.path.join(clone, "results", f + ".json"))

a = "src/analysis/"
STEPS = [
    [a + "evidence_grade.py", "extract", data, sb_w],
    [a + "evidence_grade.py", "analyse", sb_w, "--set", "confirm"],
    [a + "evidence_grade.py", "analyse", sb_w, "--set", "confirm", "--corrected", data],
    [a + "evidence_grade_wyscout.py", "extract", wy, wy_w],
    [a + "evidence_grade_wyscout.py", "analyse", wy_w, "--set", "confirm"],
    [a + "forecast_opponent.py", "confirm", "statsbomb", sb_w, data],
    [a + "forecast_opponent.py", "confirm", "wyscout", wy_w, wy],
    [a + "exploratory_trust_n.py", sb_w, "--set", "confirm", "--corrected", data],
    [a + "exploratory_redundancy.py", data, sb_w],
    [a + "exploratory_red_cards.py", data, sb_w],
    [a + "exploratory_opponent_model.py", data, sb_w],
    [a + "exploratory_opponent_model_wyscout.py", wy_w, wy],
]
with open(os.path.join(work, "log.txt"), "w", encoding="utf-8") as log:
    for s in STEPS:
        print("running", " ".join(s[:2]), flush=True)
        r = subprocess.run([sys.executable, "-X", "utf8"] + s, cwd=clone, stdout=log, stderr=subprocess.STDOUT)
        if r.returncode:
            sys.exit(f"{s[0]} failed (exit {r.returncode}), see {work}/log.txt")


def same(x, y):
    if isinstance(x, dict) and isinstance(y, dict):
        return x.keys() == y.keys() and all(same(x[k], y[k]) for k in x)
    if isinstance(x, list) and isinstance(y, list):
        return len(x) == len(y) and all(same(u, v) for u, v in zip(x, y))
    if isinstance(x, float) or isinstance(y, float):
        return isinstance(x, (int, float)) and isinstance(y, (int, float)) and abs(x - y) <= 1e-9
    return x == y


bad = 0
for f in FILES:
    old = json.load(open(os.path.join(root, "results", f + ".json"), encoding="utf-8"))
    new = json.load(open(os.path.join(clone, "results", f + ".json"), encoding="utf-8"))
    ok = same(old, new)
    bad += not ok
    print("same     " if ok else "DIFFERENT", f)
print(f"\nsame: {len(FILES) - bad}, different: {bad}")
sys.exit(1 if bad else 0)
