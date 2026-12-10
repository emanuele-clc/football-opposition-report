/* One A4 page for the coach, made from the same numbers as the game plan. */
import { useEffect, useState } from "react";
import { api, type GamePlan as Plan, type GPEvents, type TeamData } from "../api";
import { GradeMark, HintSteps, Icon, Pitch } from "../charts";
import { fmt, place } from "../format";
import { PROVIDER, PROVIDER_NAME } from "../provider";
import { Shape } from "./GamePlan";

/* One A4 page for the coach: built from the same numbers as Game plan, nothing new is estimated here. */

export default function CoachSheet({ d }: { d: TeamData }) {
  const mine = (() => {
    try {
      return new URLSearchParams(location.search).get("mine") ?? localStorage.getItem("oppreport.mine") ?? "";
    } catch {
      return "";
    }
  })();
  const [P, setP] = useState<Plan | null>(null);
  const [E, setE] = useState<GPEvents | null>(null);
  useEffect(() => {
    api
      .gameplan(d.key, mine && mine !== d.key ? mine : "")
      .then(setP)
      .catch(() => setP(null));
    api
      .gameplanEvents(d.key)
      .then(setE)
      .catch(() => setE(null));
  }, [d.key, mine]);
  if (!P)
    return (
      <div className="state">
        <p>Loading…</p>
      </div>
    );
  const fo = P.formations.opponent?.most_used[0];
  const fm = P.formations.mine?.most_used[0];
  const role = (id: string) => E?.players.find((r) => r.id === id)?.top[0];
  const weak = P.pressure_zones?.zones.filter((z) => z.weaker).sort((a, b) => (a.diff ?? 0) - (b.diff ?? 0))[0];
  const slot = E ? [...E.timeline].sort((a, b) => b.goals_for - a.goals_for)[0] : null;
  const recentGoals =
    E?.goals
      ?.filter((g) => g.side === "for")
      .slice(-3)
      .reverse() ?? [];
  const gf = E?.goals?.filter((g) => g.side === "for").length,
    ga = E?.goals?.filter((g) => g.side === "against").length;

  return (
    <div className="coach">
      <div className="coach-actions no-print">
        <a href={`#/${d.key}/gameplan`}>← Game plan</a>
        <button type="button" className="icon-btn" onClick={() => window.print()}>
          {Icon.print}
          <span>Print (A4)</span>
        </button>
      </div>
      <header className="coach-head">
        <div>
          <small>Opponent</small>
          <h1>{d.team}</h1>
          <p>
            {d.matches} matches · {d.period}
            {P.mine ? ` · prepared for ${P.mine}` : ""}
          </p>
        </div>
        <div className="coach-shape">
          <Pitch label="Starting formations">
            {fm && <Shape raw={fm.raw} side="left" />}
            {fo && <Shape raw={fo.raw} side="right" />}
          </Pitch>
          <p>
            <b>{fo?.formation ?? "?"}</b> in{" "}
            {fo ? Math.round((100 * fo.matches) / (P.formations.opponent?.matches ?? 1)) : 0}% of matches
            {fm ? (
              <>
                {" "}
                · you: <b>{fm.formation}</b>
              </>
            ) : null}
          </p>
        </div>
      </header>

      <section className="coach-block">
        <h2>What matters</h2>
        <p className="coach-how">{`How it is chosen: a point shows up when ${d.team} is among the ${P.k} highest or lowest of the ${P.teams_in_folder} teams in this folder for a number.${P.brief.priorities.length > 1 ? ` The ${P.brief.priorities.length} shown are the most extreme ones.` : ""}`}</p>
        <ol>
          {(P.brief.priorities.length
            ? P.brief.priorities
            : [{ title: "Nothing in their numbers is at the extremes: prepare as usual and use the video." }]
          ).map((t, i) => (
            <li key={i}>
              <p className="brief-title">
                {t.why && <GradeMark g={t.grade} none />}
                <b>{t.title}</b>
              </p>
              <HintSteps why={t.why} numbers={t.numbers} look={t.look} grade={t.why ? (t.grade ?? null) : undefined} />
            </li>
          ))}
        </ol>
      </section>

      <div className="coach-grid">
        <section className="coach-block">
          <h2>How they play</h2>
          <p className="coach-how">{`How it is chosen: the 5 numbers where ${d.team} is furthest from the middle of the ${P.teams_in_folder} teams here. The letter says how reliable the number is (A best, D worst; – not checked).`}</p>
          <ul>
            {P.profile.slice(0, 5).map((r) => (
              <li key={r.id}>
                <GradeMark g={r.grade} none />
                {r.label}: <b>{fmt(r.value, r.unit as "num")}</b>{" "}
                <small>({r.provisional ? "not ranked: few matches" : place(r.rank, r.of)})</small>
              </li>
            ))}
          </ul>
        </section>
        <section className="coach-block">
          <h2>Key players</h2>
          <p className="coach-how">
            {E?.ranked_by === "per90"
              ? `How it is chosen: for each role, the player with the highest number per 90 minutes, among players with at least ${E.min_minutes ?? 0} minutes.`
              : "How it is chosen: for each role, the player with the highest number in the season."}
          </p>
          <ul>
            {[
              ["buildup", "Build-up goes through"],
              ["xg", "Main threat"],
              ["corners", "Corners"],
              ["losses", "Loses the ball in own half"],
            ].map(([id, l]) => {
              const p = role(id);
              const unit = E?.players.find((r) => r.id === id)?.unit ?? "";
              const per90 = E?.ranked_by === "per90" && p?.per90 != null;
              return p ? (
                <li key={id}>
                  {l}:{" "}
                  <b>
                    {p.shirt != null ? `#${p.shirt} ` : ""}
                    {p.player}
                  </b>
                  {p.keeper ? " (GK)" : ""}
                  <small className="coach-why">
                    {per90
                      ? `${fmt(p.per90!, id === "xg" ? "num2" : "num")} ${unit} per 90 minutes (${p.minutes} minutes played).`
                      : `${fmt(p.total, id === "xg" ? "num2" : "num")} ${unit} in the season.`}
                    {id === "losses" && p.keeper ? " A goalkeeper here is mostly long balls that do not arrive." : ""}
                    {id === "losses" && !p.keeper ? " Players who have the ball most also lose it most: read it with build-up." : ""}
                  </small>
                </li>
              ) : null;
            })}
          </ul>
        </section>
        <section className="coach-block">
          <h2>Pressing them</h2>
          <p className="coach-how">
            How it is chosen: their own half split into 9 zones; for each zone, how many of their passes under pressure
            arrive, compared with the other teams in the same zone. Shown: the zone with the biggest gap (at least 5
            points and 40 passes). Not graded.
          </p>
          <p>
            {weak ? (
              <>
                Weakest zone under pressure:{" "}
                <b>
                  {`${weak.y0 === 0 ? "left" : weak.y0 < 30 ? "centre" : "right"}, ${weak.x0 === 0 ? "around their own box" : weak.x0 === 20 ? "in their own third" : "just inside their half"}`}
                </b>
                . {`They complete ${Math.round(100 * weak.up_completion)}% of passes there, the other teams ${Math.round(100 * (weak.ref_completion ?? 0))}% (${weak.under_pressure} passes under pressure).`}
              </>
            ) : (
              <>No own-half zone where they are clearly worse than other teams under pressure.</>
            )}
          </p>
        </section>
        <section className="coach-block">
          <h2>Goals</h2>
          <p className="coach-how">{`All their goals in the ${d.matches} matches, own goals included. After the name: how the move started.`}</p>
          <p>
            {gf ?? "–"} scored, {ga ?? "–"} conceded.
            {slot ? (
              <>
                {" "}
                Most goals scored {slot.slot}' ({slot.goals_for}).
              </>
            ) : null}
          </p>
          {recentGoals.length > 0 && (
            <>
              <p>Their last {recentGoals.length} goals:</p>
              <ul>
                {recentGoals.map((g, i) => (
                  <li key={i}>
                    <small>
                      {g.date} vs {g.opponent} {g.minute}'
                    </small>{" "}
                    {g.scorer}
                    {g.origin.toLowerCase() !== g.scorer.toLowerCase() ? ` · ${g.origin}` : ""}
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
      </div>

      {P.watch_first && (
        <section className="coach-block">
          <h2>Watch first</h2>
          <p className="coach-how">{`How they are chosen: ${P.watch_first.rule}.`}</p>
          <ol>
            {P.watch_first.matches.slice(0, 3).map((m) => (
              <li key={m.match}>
                {m.date} vs <b>{m.opponent}</b> {m.score}{" "}
                <small>
                  ({m.opp_formation ? m.opp_formation.split("").join("-") : "–"}, opp. PPDA {m.opp_ppda.toFixed(1)})
                </small>
              </li>
            ))}
          </ol>
        </section>
      )}
      <p className="coach-foot">
        {`Descriptive, from ${PROVIDER_NAME} open data. Hints say where to look on video, not what will win. Letters: evidence grade of the number (checked on ${PROVIDER === "wyscout" ? 96 : 70} unseen ${PROVIDER_NAME} teams), A reliable,`} B useful, C partly reliable, D not reliable, – not
        graded. Families (B1, A2…) are slices of a continuum and do not explain shots better than where a sequence
        ends. Automated Football Opposition Report.
      </p>
    </div>
  );
}
