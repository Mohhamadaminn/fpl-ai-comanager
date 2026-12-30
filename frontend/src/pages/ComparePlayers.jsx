import { lazy, Suspense, useEffect, useRef, useState } from "react";
import PlayerSearchSelect from "../components/PlayerSearchSelect";
import SquadCheck from "../components/SquadCheck";
import FollowBanner from "../components/FollowBanner";
import PlayerPhoto from "../components/PlayerPhoto";
import { comparePlayers } from "../api/compare";
import { useI18n } from "../i18n";
import { apiErrorMessage } from "../utils/apiError";

// recharts is the bulk of the bundle and is only needed once a comparison is shown.
const ComparisonRadar = lazy(() => import("../components/ComparisonRadar"));

const HORIZONS = [1, 2, 3, 4, 5];

// Shown on the radar only; the stat table below skips it.
const TABLE_HIDDEN_KEYS = ["minutes_per_game"];


// Scores are shown as whole numbers, so the gap is worked out from the displayed numbers:
// what the user reads on the cards always matches what the note says.
function closeCallText(scoreA, scoreB, t, tp) {
  const gap = Math.abs(Math.round(scoreA) - Math.round(scoreB));
  if (gap === 0) return t("compare.closeSame");
  return tp("compare.close", gap);
}

// "31 pts · 2 returns · 1 haul" is long for a table cell, so the parts are stacked: the headline number on
// top, the details below it in smaller type.
function StatText({ text }) {
  const parts = String(text).split(" · ");
  if (parts.length < 2) return text;
  return (
    <>
      <span className="stat-main">{parts[0]}</span>
      {parts.slice(1).map((part) => (
        <span className="stat-sub" key={part}>{part}</span>
      ))}
    </>
  );
}

function fixturesLine(fixtures, t) {
  if (!fixtures || fixtures.length === 0) return t("compare.noFixture");
  return fixtures
    .map((f) => `${f.opponent} (${f.home ? "H" : "A"})`)
    .join(" · ");
}


function cardStatus(entry, t) {
  if (entry.recommended === false) return { label: t("compare.notRecommended"), kind: "out" };
  const chance = entry.availability?.multiplier;
  if (chance != null && chance < 1) return { label: t("compare.doubtful"), kind: "doubtful" };
  return null;
}

// Plain-English notes from the API: availability, long absences, just back from injury.
function PlayerNotes({ notes }) {
  if (!notes || notes.length === 0) return null;
  return (
    <ul className="compare-card-notes">
      {notes.map((n) => (
        <li key={n.type} className={`compare-card-note compare-card-note--${n.level}`}>
          {n.text}
        </li>
      ))}
    </ul>
  );
}

function ComparePlayers() {
  const { lang, t, tp, gw } = useI18n();
  const [playerA, setPlayerA] = useState(null);
  const [playerB, setPlayerB] = useState(null);
  const [horizon, setHorizon] = useState(1);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const position = playerA?.position || playerB?.position || null;

  async function handleCompare() {
    setLoading(true);
    setError(null);
    try {
      const data = await comparePlayers(playerA.id, playerB.id, horizon, lang);
      setResult(data);
    } catch (e) {
      setError(apiErrorMessage(e, t));
    } finally {
      setLoading(false);
    }
  }

  // The result text (labels, notes, verdict) comes from the API in one language. When the visitor
  // switches language, ask again so the whole result is in the new language.
  const shownLang = useRef(lang);
  useEffect(() => {
    if (shownLang.current === lang) return;
    shownLang.current = lang;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (result && playerA && playerB) handleCompare();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang]);

  const entryA = result?.players[playerA?.id];
  const entryB = result?.players[playerB?.id];

  return (
    <div className="compare-page">
      <header className="compare-header">
        <span className="compare-eyebrow">{t("compare.eyebrow")}</span>
        <h2>{t("compare.title")}</h2>
        <p>{t("compare.intro")}</p>
      </header>

      <div className="compare-selectors">
        <PlayerSearchSelect
          label={t("compare.playerA")}
          position={position}
          excludeId={playerB?.id}
          value={playerA}
          onSelect={(p) => { setPlayerA(p); setResult(null); setError(null); }}
        />
        <span className="compare-vs">{t("compare.vs")}</span>
        <PlayerSearchSelect
          label={t("compare.playerB")}
          position={position}
          excludeId={playerA?.id}
          value={playerB}
          onSelect={(p) => { setPlayerB(p); setResult(null); setError(null); }}
        />
      </div>

      <div className="compare-horizon" role="group" aria-label={t("compare.lookAheadAria")}>
        <span className="compare-horizon-label">{t("compare.lookAhead")}</span>
        <div className="compare-horizon-options">
          {HORIZONS.map((n) => (
            <button
              key={n}
              type="button"
              className={`compare-horizon-option ${n === horizon ? "active" : ""}`}
              aria-pressed={n === horizon}
              onClick={() => { setHorizon(n); setResult(null); setError(null); }}
            >
              {n}
            </button>
          ))}
        </div>
        <span className="compare-horizon-hint">{tp("compare.horizon", horizon)}</span>
      </div>

      <div className="compare-action">
        <button
          className="compare-button"
          disabled={!playerA || !playerB || loading}
          onClick={handleCompare}
        >
          {loading ? (
            <span className="compare-button-loading">
              <span className="compare-spinner" /> {t("compare.loading")}
            </span>
          ) : (
            t("compare.button")
          )}
        </button>
      </div>

      {error && <p className="compare-error">{error}</p>}

      {!result && !loading && !error && (playerA || playerB) && (
        <p className="compare-empty-hint">
          {playerA && playerB
            ? t("compare.ready")
            : t("compare.pickSecond")}
        </p>
      )}

      {loading && (
        <div className="compare-skeleton">
          <div className="compare-skeleton-card" />
          <div className="compare-skeleton-card" />
        </div>
      )}

      {result && entryA && entryB && (
        <div className="compare-results reveal">
          <span className="compare-gw">{gw(result.gameweek)}</span>

          {result.caution && <p className="compare-caution">{result.caution}</p>}

          <div className="compare-cards">
            {[entryA, entryB].map((entry) => {
              // A player who is ruled out is never shown as the better pick, and when the scores are
              // level nobody is (the API then sends no winner_id).
              const isWinner =
                !result.tie && entry.id === result.winner_id && entry.recommended !== false;
              const status = cardStatus(entry, t);
              const ruledOut = entry.recommended === false;
              const reserveStatusRow = Boolean(cardStatus(entryA, t) || cardStatus(entryB, t));
              return (
                <div
                  key={entry.id}
                  className={`compare-card ${isWinner ? "winner" : ""}`}
                >
                  {isWinner && (
                    <span className="winner-badge">
                      {result.close_call ? t("compare.slightEdge") : t("compare.betterPick")}
                    </span>
                  )}
                  <PlayerPhoto
                    className="compare-card-photo"
                    name={entry.name}
                    photoUrl={entry.photo_url}
                  />
                  <h3>{entry.name}</h3>
                  <p className="compare-card-meta">
                    {entry.team} · {entry.position} · £{entry.price}m
                  </p>
                  {reserveStatusRow && (
                    <div className="compare-card-status">
                      {status && (
                        <span className={`player-status-badge player-status-badge--${status.kind}`}>
                          {status.label}
                        </span>
                      )}
                    </div>
                  )}
                  <div className={`compare-score ${ruledOut ? "compare-score--out" : ""}`}>
                    <span className="compare-score-value">{Math.round(entry.score)}</span>
                    <span className="compare-score-label">{ruledOut ? t("compare.scoreIfFit") : t("compare.score")}</span>
                  </div>
                  <p className="compare-card-fixtures">{fixturesLine(entry.fixtures, t)}</p>
                  <PlayerNotes notes={entry.notes} />
                </div>
              );
            })}
          </div>

          {result.tie ? (
            <p className="compare-close-note">
              {t("compare.tie")}
            </p>
          ) : (
            result.close_call && (
              <p className="compare-close-note">
                {closeCallText(entryA.score, entryB.score, t, tp)}
              </p>
            )
          )}

          <p className="compare-score-explain">
            {t("compare.scoreExplain")}
          </p>

          <p className="compare-score-note">
            {t("compare.scoreNote")}
          </p>

          <div className="compare-chart-wrap">
            <Suspense fallback={null}>
              <ComparisonRadar playerA={entryA} playerB={entryB} />
            </Suspense>
          </div>

          <div className="compare-stat-table">
            {/* Column heads: same names, colours and order as the radar legend (A = green, B = blue). */}
            <div className="compare-stat-row compare-stat-head">
              <span className="compare-stat-value left compare-side-a">
                <i className="compare-dot compare-dot--a" />
                {entryA.name}
              </span>
              <span className="compare-stat-label" />
              <span className="compare-stat-value right compare-side-b">
                {entryB.name}
                <i className="compare-dot compare-dot--b" />
              </span>
            </div>
            {Object.keys(entryA.breakdown)
              .filter((key) => !TABLE_HIDDEN_KEYS.includes(key))
              .map((key) => {
                const a = entryA.breakdown[key];
                const b = entryB.breakdown[key];
                // The better side is decided by the score (what the radar draws), not by the raw
                // number, because for fixtures (FDR) and goals conceded a lower number is better.
                const diff = (a.score ?? 0) - (b.score ?? 0);
                let better = Math.abs(diff) < 0.5 ? null : diff > 0 ? "a" : "b";
                // Rows shown as a rounded "x / 10" must not highlight a side when both show the same number.
                if (a.display != null && a.display === b.display) better = null;
                return (
                  <div className="compare-stat-row" key={key}>
                    <span className={`compare-stat-value left ${better === "a" ? "compare-better-a" : ""} ${a.display?.includes(" · ") ? "stat-stacked" : ""}`}>
                      {a.display != null ? <StatText text={a.display} /> : a.value ?? "-"}
                    </span>
                    <span className="compare-stat-label" title={a.description || undefined}>
                      {a.label || key}
                    </span>
                    <span className={`compare-stat-value right ${better === "b" ? "compare-better-b" : ""} ${b.display?.includes(" · ") ? "stat-stacked" : ""}`}>
                      {b.display != null ? <StatText text={b.display} /> : b.value ?? "-"}
                    </span>
                  </div>
                );
              })}
              {(() => {
                const sa = entryA.breakdown.form?.season_points_per_game;
                const sb = entryB.breakdown.form?.season_points_per_game;
                if (sa == null || sb == null) return null;
                const better = sa === sb ? null : sa > sb ? "a" : "b";
                return (
                  <div className="compare-stat-row">
                    <span className={`compare-stat-value left ${better === "a" ? "compare-better-a" : ""}`}>{sa.toFixed(1)}</span>
                    <span className="compare-stat-label">{t("compare.seasonPpa")}</span>
                    <span className={`compare-stat-value right ${better === "b" ? "compare-better-b" : ""}`}>{sb.toFixed(1)}</span>
                  </div>
                );
              })()}
            <p className="compare-stat-hint">
              {t("compare.statHint")}
            </p>
            {/* Short definition of every field, also readable on touch screens where hover does not exist. */}
            <details className="compare-glossary">
              <summary>{t("compare.glossary")}</summary>
              <dl>
                {Object.keys(entryA.breakdown)
                  .filter((key) => entryA.breakdown[key].description)
                  .map((key) => (
                    <div key={key}>
                      <dt>{entryA.breakdown[key].label || key}</dt>
                      <dd>{entryA.breakdown[key].description}</dd>
                    </div>
                  ))}
              </dl>
            </details>
          </div>

          {result.verdict && (
            <div className="compare-verdict">
              <span className="compare-verdict-label">{t("compare.verdict")}</span>
              {result.verdict_parts?.length ? (
                result.verdict_parts.map((part) => (
                  <p key={part.key}>
                    <strong className="compare-verdict-part">{part.label}:</strong> {part.text}
                  </p>
                ))
              ) : (
                <p>{result.verdict}</p>
              )}
            </div>
          )}

          <FollowBanner />
        </div>
      )}

      <SquadCheck />
    </div>
  );
}

export default ComparePlayers;