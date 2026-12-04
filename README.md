<div align="center">

# Automated Football Opposition Report

**Know how the next opponent plays, and how far each number can be trusted, from data anyone can download.**

<img src="docs/img/replay.gif" alt="Replay of a 19-pass Leverkusen build-up that ended in a goal" width="640">

<sub>Leverkusen vs Wolfsburg, 2023/24: a 19-pass build-up that ended in a goal, rebuilt from event data.</sub>

<br><br>

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-app-61DAFB?logo=react&logoColor=black)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![Data](https://img.shields.io/badge/data-StatsBomb%20Open%20Data-E8463A)
![Runs locally](https://img.shields.io/badge/runs-locally-1F3A5F)

Master's thesis · Emanuele Colecchia · UNICAL / FH OÖ Hagenberg

</div>

---

## The thesis in short

Before every match, club analysts prepare an **opposition report**: a list of statements about the next opponent, such as "their goal kicks go short 40% of the time" or "PPDA 12.6". Analysts act on these statements, but nobody measures whether they actually hold in the next match. A number computed from five matches can look as solid as one computed from thirty.

This thesis builds an opposition report from event data (every pass, carry and shot with its position on the pitch) that states, **next to every number, how far it can be trusted**, with a grade from A to D. The grade is not an opinion. It comes from two measured properties of each type of statement:

- **Forecast skill:** does the value from past matches predict the value in the next match better than the league average?
- **Discrimination:** over a season, does the number really separate teams, or is most of the difference sampling noise? (after Franks et al., 2016)

**A** = strong forecast and high discrimination; **D** = neither. Every grade is shown in the report, D included.

### Research questions

| | Question | Answer |
|---|---|---|
| **RQ1** | Which statements of the report are reliable for the next match, and do the grades hold on a second data provider? | Graded on 70 unseen StatsBomb teams: **4 A, 13 B, 15 C, 2 D**. On Wyscout 2017/18 (96 teams): same letter in **21 of 29** statements (72%; the rule fixed beforehand was 70%), none two letters apart. **The grades hold, just.** |
| **RQ2** | Does a forecast that accounts for the next opponent and the venue (using only matches already played) beat the season average, and does it change which statements are reliable? | **Yes.** Better in 21 of 30 statements on StatsBomb (70 teams) and 18 of 25 on Wyscout (96 teams), worse in 2 and 1. Largest gains for pressing (PPDA) and shots; PPDA moves from C to A on both providers. |
| RQ3 (optional) | Do the grades help analysts decide what to rely on? | Not done yet: needs analysts. |

Every confirmatory test follows the same rule: the protocol (hypotheses, thresholds, decision rule) is committed **before** the single run, and result files are committed unedited. Negative results are reported. Protocols: `docs/protocol_*.md`; results: `results/`.

### Exploratory follow-ups (November 2026)

After feedback from an analyst and from the supervisors, four questions were studied on the same 70 StatsBomb teams. Each has its own protocol, committed before one single run, but all are **exploratory**: they explain the grades, they do not change them.

| Question | Answer | Protocol · result |
|---|---|---|
| **A. How many matches are needed?** | The discrimination D gives the number of matches directly (Spearman-Brown). Checked against D on the first 3-20 matches of each team: median gap 0.027-0.049 (rule: below 0.10), so **the formula holds**. Passes per sequence: useful after 2 matches, reliable after 5; PPDA 9 / 28; final-third pressures 10 / 29; corners ending in a shot: never within a season. | `protocol_trust_n.md` · `exploratory_trust_n.json` |
| **B. Does a number change with the opponent's style?** | Opponents grouped by style (k-means, k = 3 per league, past matches only). **23 of 30** statements change with the style; strongest is PPDA (+0.26, partly by construction). The groups do **not** forecast better than the single opponent (worse than the RQ2 forecast in 12 of 30). Replicated on Wyscout 2017/18, 96 teams: same label in 18 of 25, exactly on the threshold. | `protocol_opponent_model.md`, `protocol_opponent_model_wyscout.md` · `exploratory_opponent_model.json`, `exploratory_opponent_model_wyscout.json` |
| **Red cards** | Leaving out matches with a red card changes the grade of 2 of 34 statements: D26 (height of defensive actions) goes from B to C, P16 (far-post corners) stays C with lower D. The grades are essentially unchanged. | `protocol_red_cards.md` · `exploratory_red_cards.json` |
| **Fewer, explainable numbers** | Redundancy between statements: a core of **12** statements, 13 useful only as a hint, 5 set aside (near-duplicates, e.g. S02 and S06, rank correlation 0.96), 4 not testable. | `protocol_redundancy.md` · `exploratory_redundancy.json` |

All four are shown in the app (Evidence page, "More detail"). The whole set, RQ1, RQ2 and these runs, was rerun from a clean clone on 1 December 2026 with `tests/reproduce_rq.py`: all results identical.

### Where to start reading

| To see | Open |
|---|---|
| RQ1: how the grade is computed, then the check on Wyscout | [docs/protocol_evidence_grade.md](docs/protocol_evidence_grade.md), [docs/protocol_evidence_grade_wyscout.md](docs/protocol_evidence_grade_wyscout.md) |
| RQ2: the forecast with opponent and venue | [docs/protocol_opponent_forecast.md](docs/protocol_opponent_forecast.md) |
| The result files of RQ1 and RQ2 | `results/evidence_grade_corrected.json`, `results/evidence_grade_wyscout.json`, `results/opponent_forecast_statsbomb.json`, `results/opponent_forecast_wyscout.json` |
| A finished report, without installing anything | [examples/prep_Bayer_Leverkusen.html](examples/prep_Bayer_Leverkusen.html) (download and open in a browser) |

## The report tool

The grades live inside a working prototype: a local web app that builds the report for any team, shows each finding with the clips behind it, and puts the grade next to every headline number.

```mermaid
flowchart LR
    A["Match events<br/>StatsBomb or any provider"] --> B["Analysis<br/>possessions, restarts,<br/>set pieces, transitions"]
    B --> C["Report<br/>numbers with ranges<br/>and ranks vs other teams"]
    C --> D["Clips<br/>replays, CSV"]
```

### What you get

<table>
<tr>
<td width="50%"><img src="docs/img/overview.png" alt="Overview of a team"></td>
<td width="50%"><img src="docs/img/clips.png" alt="Clip list with filters and replay"></td>
</tr>
<tr>
<td><b>Overview.</b> The team's typical build-up replayed pass by pass, and the five facts where it differs most from the other teams.</td>
<td><b>Clips.</b> Every possession with match and minute. Filter (for example "ended in a goal"), watch, and export for the video tool.</td>
</tr>
</table>

| Section | What it shows |
|---|---|
| **Build-up** | Possessions grouped into families (B1-B5 near the own goal, A1-A3 further up), with share, shot rate and stability |
| **Restarts** | Goal kicks, keeper distributions, throw-ins: short or long, which side, what happens next |
| **Set pieces** | Corners and free kicks: delivery zones, takers, receivers, shots and goals |
| **Transitions** | Where the ball is lost and won back, counter-press, shots in the next 10 seconds |
| **Defending** | Pressing (PPDA), pressures by zone, shots conceded |
| **Key players** | Who receives in the build-up, who creates danger, who takes set pieces; ranked per 90 minutes played (at least 270 minutes) |
| **Threat (xT)** | Which passes and carries move the ball into dangerous zones |

## Earlier results: the build-up families

Before the evidence grade, the thesis tested the report's main analysis (build-up possessions grouped into families) on 10 teams: Leverkusen 2023/24 and nine teams from the 2015/16 Premier League, La Liga, Serie A and Ligue 1. These results are why the thesis moved from "find the opponent's patterns" to "say how much each number can be trusted".

| Question | Answer |
|---|---|
| Do the build-up patterns hold up in matches the method has not seen? | **Yes**, in 8 of 10 teams |
| What makes them predictable? | Almost only how the possession starts (goal kick, throw-in, regain) |
| Are they clearly separate styles? | **Weakly.** They are better seen as slices of one continuum |
| Do they explain shots better than a simple rule? | **No**, in 0 of 10 teams |
| Can corner set-ups be exploited? | Not shown. The test could only have found very large effects |

## Try it

You need **Python 3.13** and **Node.js**. On Windows, in PowerShell:

```powershell
git clone https://github.com/emanuele-clc/football-opposition-report
cd football-opposition-report
pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File .\start_app.ps1
```

The app opens at **http://127.0.0.1:8765** with four example teams, in two versions: **StatsBomb** (2015/16, Leverkusen 2023/24) and **Wyscout** (2017/18), chosen with the switch at the top left. The two are never mixed: values and ranks come from one provider, and each uses the grades computed on its own data. Everything runs on your computer and nothing is uploaded.

<details>
<summary><b>Make a report for another team</b></summary>

<br>

```powershell
cd <data_folder>                                                              # downloads go into the current folder
python -X utf8 <repo>\src\analysis\download_data.py 9 281 "Bayer Leverkusen"     # StatsBomb events -> matches\ and ev\
python -X utf8 <repo>\src\oppreport.py --statsbomb matches\9_281.json --data-dir . --team "Bayer Leverkusen" --out reports
python -X utf8 <repo>\src\oppreport.py --csv events.csv --team "Team name" --out reports   # data from any other provider
```

To cut the clips of one match from its video (one MP4 per clip plus a playlist, usable in any video tool), use `clips_to_mp4.py`. It was removed with `archive/` on 8 Nov 2026 and is kept in git commit 7d6a28f: get it with `git show 7d6a28f:archive/clips_to_mp4.py > clips_to_mp4.py`, then:

```powershell
python -X utf8 clips_to_mp4.py reports\clips_<Team>.csv match.mp4 clips_out --match <match_id> --half1 <s> --half2 <s> --shot
```

`--half1` / `--half2` = the video second at which each half kicks off. Checked on a test video with a burnt-in match clock: cuts start on the second.

Then start the app on that folder: `.\start_app.ps1 -DataDir <data_folder>`. Always use `python -X utf8` on Windows (team names have accents). Format for other providers: [docs/data_format.md](docs/data_format.md).

</details>

<details>
<summary><b>Check the results yourself</b></summary>

<br>

Each confirmatory test has a protocol in `docs/protocol_*.md`, committed before the run. Result files in `results/` are committed unedited.

```powershell
python -X utf8 tests\reproduce_results.py <data_dir> <new_work_dir>   # reruns the tests: 41/41 files identical
python -X utf8 tests\reproduce_sheets.py <data_dir>                    # reruns the report sheets: 50/50 identical
python -X utf8 tests\test_app_api.py                                   # app checks
```

Every analysis step: [docs/pipeline.md](docs/pipeline.md).

</details>

<details>
<summary><b>Use the Wyscout data (RQ1 and RQ2)</b></summary>

<br>

The second provider is the Wyscout public data set (Pappalardo et al., 2019, CC BY 4.0): the 2017/18 season of the Premier League, La Liga, Serie A, Bundesliga and Ligue 1. The raw files are not in this repository.

1. From the [figshare collection](https://figshare.com/collections/Soccer_match_event_dataset/4415000) download `events.zip`, `matches.zip`, `teams.json` and `players.json` into one folder (`<wy_raw>`) and unzip the two archives there.
2. Convert each league to the generic format, one folder per country (`England`, `France`, `Germany`, `Italy`, `Spain`). Example for Italy:

```powershell
python -X utf8 src\adapters\wyscout_to_generic_csv.py <wy_raw>\events_Italy.json <wy_raw>\matches_Italy.json <wy_raw>\teams.json <wy_raw>\players.json "ALL" italy.csv
python -X utf8 src\adapters\generic_csv.py italy.csv <wy_dir>\Italy
```

3. Extract the per-match values of all 98 teams (long; teams already done are skipped):

```powershell
python -X utf8 src\analysis\evidence_grade_wyscout.py extract <wy_dir> <wy_work_dir>
```

The confirmatory steps (`evidence_grade_wyscout.py analyse --set confirm`, `forecast_opponent.py confirm wyscout ...`) refuse to run when the result file already exists: each test is run once, on purpose. To check a number, read the committed file in `results/`. Wyscout has no pressures and no xG, so 5 statements cannot be tested, and possessions are rebuilt from the event order. Details: [docs/protocol_evidence_grade_wyscout.md](docs/protocol_evidence_grade_wyscout.md).

</details>

<details>
<summary><b>What is in this repository</b></summary>

<br>

```
src/analysis/     the thesis analyses: download, sequences, families, held-out validation, 10-team replication,
                  simple-rule test, corners (L3), evidence grade (RQ1, StatsBomb and Wyscout), opponent-adjusted forecast (RQ2)
src/report/       report sheets and clip lists
src/adapters/     provider adapters (generic CSV, StatsBomb, Wyscout)
src/oppreport.py  one command for the whole report
app/              local web app (FastAPI + React), see app/README.md
tests/            reproducibility and app tests
docs/             thesis outline, protocols, detailed results, data format, analyst guide
results/          result files of every run (JSON, committed unedited)
examples/         example outputs for 4 teams, StatsBomb (the app's default data)
examples_wyscout/ the same 4 teams on Wyscout data
data_info/        competition and match lists (raw events are not included)
```

Until 6 November 2026 the analyses were in four folders `src/week1`-`src/week4` (the order of the work); the protocols, written before each run, cite those old paths, and docs/pipeline.md says which file replaced which. The code at each protocol's commit is in the git history. Some keys inside older result files are in Italian (for example `nota`, `verdetto`): the files are kept exactly as each run wrote them.

</details>

## Limits

- It **describes** how a team plays. It does not say what will work against them.
- Families are numbered (B1, A2), not named: an analyst names them after watching the clips.
- The families were tested on ten teams, nine of them from one season (2015/16); the grades on public StatsBomb and Wyscout data only. Not yet tried on real club data or reviewed by an analyst.

---

<div align="center">
<sub>Data: <a href="https://github.com/statsbomb/open-data">StatsBomb Open Data</a> (StatsBomb, 2024), non-commercial licence · <a href="https://figshare.com/collections/Soccer_match_event_dataset/4415000">Wyscout public data</a> (Pappalardo et al., 2019), CC BY 4.0.</sub>
</div>
