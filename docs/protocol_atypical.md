# Unusual matches: was a match far from what the team, the opponent's style and the venue predict? (exploratory, proposal C)

Written on 4 December 2026, before any run of `src/analysis/exploratory_atypical.py`. **Exploratory**: it adds a note next to single matches ("unusual match") and does not change the A-D grade, RQ2, proposal B or their files. It follows the supervisor's notes of 16 November 2026 on the first draft of this proposal: no sum of squared z-scores (wrong with correlated statements), a robust Mahalanobis distance instead, computed on the residuals of the opponent model of proposal B, with only past matches, and validated against external facts (sending-offs, early goals). Plain explanation: `docs/spiegazione/13_proposta_C_spiegata.md` (local).

## Question
1. **Q1 (main).** Does a match that the method flags as unusual contain, more often than the others, an event that everybody agrees makes a match unusual: a **sending-off in the first half**?
2. **Q2 (secondary, same rule).** The same for an **early goal** (a goal in the first 15 minutes) and for a **big final margin** (3 goals or more).
3. **Q3 (check).** Does a second method that makes no assumption of normal data (Isolation Forest) flag mostly the same matches?

The method never sees cards, goals or the score: they are used only to check it.

## What was already seen before this protocol (declared)
- All results of the grade, RQ2, proposal A, proposal B (StatsBomb and Wyscout), red cards and redundancy. In particular the red-card study (`results/exploratory_red_cards.json`) showed that matches with a sending-off move few grades; the redundancy study gave the core of 12 statements used here.
- No distance, outlier score or flag of single matches was ever computed on any team before this protocol. The script is run once on the 9 development teams (`results/exploratory_atypical_dev.json`) **only to check that the code runs**; nothing below is changed after that run, except bugs in the code (declared in the commit if any).

## Data
The 80 extracted teams of the grade (StatsBomb 2015/16: Premier League, La Liga, Serie A, Ligue 1), per-match values from `evidence_grade.py extract`, with the correction of note 1 of the grade protocol. Subjects: the **70 confirmatory teams**. Events from `ev/` for cards and goals. Wyscout is not used (a replication would need its own protocol, as for proposal B).

## Statements (fixed)
The **core of 12** statements of `results/exploratory_redundancy.json`: S01, S02, S03, R09, R10, R12, P15, D25, D26, A29, A30, A31. They are the statements with grade A or B that are not near-duplicates of another one, so every dimension of play counts once.

## Residuals (fixed)
- For every team-match of a subject from its 6th match on, the forecast **G** of proposal B (`exploratory_opponent_model.py`, function `rows_for`, imported unchanged): mixed model fitted at the date of the match on the league's earlier matches only, with venue, the style group of the opponent and the team. D25 and D26 use the opponent's attacking groups, the other ten its defensive groups, as in proposal B.
- Residual of a statement in a match: **e = (y - G) x sqrt(w)**, where w is the denominator of the statement in that match (w = 1 for per-match counts), so that a share from 3 goal kicks weighs less than a share from 30.
- If a statement has no value in a match (w = 0, for example no goal kick or no corner), its residual is set to **0** (no information, neither unusual nor usual). The number of such cells is reported per statement.
- A match enters only if S01 has a forecast (every team-match with a known opponent from the 6th match on).
- Each match gives one vector of 12 residuals.

## Distance and flag (fixed)
- The season is split at the league's middle date, as in proposal B.
- **First half:** the location and covariance of the residual vectors of all subject team-matches are estimated with the Minimum Covariance Determinant (`sklearn.covariance.MinCovDet`, default support fraction, `random_state = 2031`), so that the unusual matches themselves do not widen what counts as normal.
- **Second half:** for each team-match, the squared robust Mahalanobis distance d² to that location with that covariance. A match is **flagged as unusual** if d² is above the 99% quantile of the chi-square with 12 degrees of freedom (26.22). For normal residuals about 1 match in 100 would be flagged by chance.
- **Second threshold (fixed now, reported next to the first):** the 99th percentile of d² of the first-half matches, in case the residuals are not normal and the chi-square threshold flags far more than 1%.
- For each flagged match, the three statements with the largest standardised residual (residual minus MCD location, divided by the MCD standard deviation), with their sign: this is the "why" shown to the analyst.

## Validation markers (fixed, from the events; never seen by the method)
Elapsed time as in `src/report/minutes.py` (each period from its own kick-off).
- **Early sending-off:** a red card or second yellow to either team in the first 45 minutes of elapsed play.
- **Early goal:** a goal by either team (shot with outcome Goal, or an own goal) in the first 15 minutes of elapsed play.
- **Big margin:** final goal difference of 3 or more (penalty shootout excluded).
- **Reference:** second-half team-matches with none of the three markers.

## Measures and reading (fixed in advance)
On the second half only.
- For each marker: the flagged share among the team-matches with the marker, the flagged share in the reference group, their **ratio**, and a 95% interval of the ratio by bootstrap over teams (2000 resamples, seed 2031).
- A marker is **detected** if the ratio is at least **2** and the lower bound of its interval is above **1**.
- **Q1:** if the early sending-off is detected, the method **finds matches that are really unusual**, and the note can go in the app. If not, the method **does not see the most obvious unusual matches**, and it stays out of the app; this is reported as it is.
- **Q2:** early goal and big margin are read with the same rule and reported as detected or not. The big margin is **partly by construction**: shots, xG and xT (A29-A31) are part of the vector and are higher in matches with many goals. Declared now.
- The overall flagged share of the second half is reported next to the nominal 1%, with both thresholds; Q1 and Q2 are read with the chi-square threshold, and the second threshold is reported as a sensitivity.
- **Q3:** Isolation Forest (500 trees, `random_state = 2031`, default settings otherwise) fitted on the first-half vectors and scored on the second half. The same number of matches as flagged by the Mahalanobis distance is taken from the top of its score. **Same matches** if at least half of the Mahalanobis-flagged matches are also in the Isolation Forest list; otherwise "the two methods disagree", reported as it is.

## Output
`results/exploratory_atypical.json`: number of team-matches in each half, empty cells per statement, MCD location and scale, the two thresholds, the flagged share with each threshold, the measures of each marker with the reading of Q1 and Q2, the Q3 overlap and reading, and the list of flagged second-half team-matches (team, date, opponent, venue, d², markers, top three statements).

## Procedure
Protocol and script committed and pushed first; one development run (code check); one run on the 70 teams; result committed unedited. The script refuses to run if the result file exists or if the protocol or the scripts differ from the pushed commit.

## Known weaknesses
- One season per league: the normal profile is estimated on the first half of the same season, and teams can change during the season.
- It depends on proposal B: what model G misses ends up in the residuals.
- Residuals of shares with few attempts are noisy even after the weighting; empty cells are set to 0.
- The chi-square threshold assumes normal residuals; the second threshold is there for that.
- 1 in 100 by chance: with about 1,300 second-half team-matches, about 13 would be flagged with nothing unusual in them.
- Sending-offs, early goals and big margins are rare: the intervals of the ratios will be wide.
- Exploratory, same team-seasons as the grade, RQ2 and proposal B; not yet replicated on a second provider.
