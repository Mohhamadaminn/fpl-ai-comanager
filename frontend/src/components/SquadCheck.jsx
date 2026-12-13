import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { getSquadExpectedPoints, getSquadInsights } from "../api/compare";
import { lockScroll } from "../utils/scrollLock";
import PlayerPhoto from "./PlayerPhoto";
import SquadXp from "./SquadXp";
import FollowBanner from "./FollowBanner";
import { useI18n } from "../i18n";
import { apiErrorMessage } from "../utils/apiError";

const STORAGE_KEY = "fpl-squad-check-team";

function readSaved() {
  try {
    return window.localStorage.getItem(STORAGE_KEY) || "";
  } catch {
    return "";
  }
}

function writeSaved(value) {
  try {
    window.localStorage.setItem(STORAGE_KEY, value);
  } catch {
    // Storage can be unavailable (private mode, blocked site data); the page works without it.
  }
}

function StatChips({ insight }) {
  const { t } = useI18n();
  const { stats, player } = insight;
  const isAttacker = player.position === "MID" || player.position === "FWD";

  return (
    <div className="squad-chips">
      <span className="squad-chip">
        {t("squad.chip.recent", { points: stats.points, n: stats.gameweeks.length })}
      </span>
      <span className="squad-chip">{t("squad.chip.season", { points: stats.season_points })}</span>
      {isAttacker ? (
        <span className="squad-chip">{stats.xgi} xGI</span>
      ) : (
        <span className="squad-chip">{stats.xgc} xGC</span>
      )}
      <span className="squad-chip">{t("squad.chip.minutes", { minutes: stats.minutes_per_gameweek })}</span>
    </div>
  );
}


function formatMoney(value) {
  return `£${Number(value).toFixed(1)}m`;
}

// How the price ceiling was reached, in words the person can check against their own squad.
function budgetExplanation(t, playerName, playerPrice, budget, bank) {
  if (budget == null) return t("squad.budgetNone", { name: playerName });
  if (bank == null) return t("squad.budgetNoBank", { budget: formatMoney(budget), name: playerName });
  return t("squad.budgetFull", {
    budget: formatMoney(budget),
    name: playerName,
    price: formatMoney(playerPrice),
    bank: formatMoney(bank),
  });
}

// "£0.7m cheaper" / "£0.3m more" / "Same price", from the price difference to the player being replaced.
function priceDiffText(diff, t) {
  if (diff == null) return null;
  const amount = Math.abs(diff);
  if (amount < 0.05) return t("squad.priceSame");
  return t(diff < 0 ? "squad.priceCheaper" : "squad.priceMore", { amount: formatMoney(amount) });
}

function ReplacementModal({ player, options, budget, bank, onClose }) {
  const { t } = useI18n();
  const closeRef = useRef(null);

  // Keep onClose in a ref so the effect below runs once per opening (the parent passes a new function
  // on every render, which would otherwise unlock and re-lock the page scroll each time).
  const onCloseRef = useRef(onClose);
  useEffect(() => {
    onCloseRef.current = onClose;
  });

  useEffect(() => {
    const unlock = lockScroll();
    const opener = document.activeElement;
    closeRef.current?.focus({ preventScroll: true });
    const onKey = (e) => {
      if (e.key === "Escape") onCloseRef.current();
    };
    document.addEventListener("keydown", onKey);
    return () => {
      unlock();
      document.removeEventListener("keydown", onKey);
      // Give focus back to the button that opened the dialog, without scrolling the page.
      if (opener instanceof HTMLElement) opener.focus({ preventScroll: true });
    };
  }, []);

  // Rendered into <body>, not inside the card. The results block above is animated (fadeInUp keeps a
  // transform on it), and a `position: fixed` element inside a transformed ancestor is positioned
  // against that ancestor instead of the screen. That is what made the dialog sit inside the page,
  // get cut off and stop scrolling.
  return createPortal(
    <div className="picker-overlay" onClick={onClose}>
      <div
        className="picker-modal replacement-modal"
        role="dialog"
        aria-modal="true"
        aria-label={t("squad.replacementsFor", { name: player.name })}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="picker-header">
          <h3>{t("squad.replacementsFor", { name: player.name })}</h3>
          <button ref={closeRef} className="picker-close" aria-label={t("common.close")} onClick={onClose}>✕</button>
        </div>

        <p className="replacement-modal-note">
          {budgetExplanation(t, player.name, player.price, budget, bank)}
        </p>

        <ul className="squad-replacement-list replacement-modal-list">
          {options.map((option) => (
            <li key={option.id} className="squad-replacement-item">
              <PlayerPhoto
                className="squad-photo"
                name={option.name}
                photoUrl={option.photo_url}
              />
              <div className="squad-replacement-info">
                <strong>{option.name}</strong>
                <span>
                  {option.team} · {option.position} · £{option.price}m
                </span>
                <div className="squad-chips">
                  {option.tier && (
                    <span className={`squad-chip squad-chip--tier${option.tier === t("squad.tierTop") ? " squad-chip--top" : ""}`}>
                      {option.tier}
                    </span>
                  )}
                  {option.popular && <span className="squad-chip squad-chip--popular">{t("squad.popular")}</span>}
                  {priceDiffText(option.price_diff, t) && (
                    <span className="squad-chip">{priceDiffText(option.price_diff, t)}</span>
                  )}
                  {option.ownership != null && (
                    <span className="squad-chip">{t("squad.owned", { percent: Number(option.ownership).toFixed(1) })}</span>
                  )}
                  <span className="squad-chip">
                    {t("squad.optionPoints", { points: option.recent_points, games: option.games })}
                  </span>
                  {option.next_fixtures && (
                    <span className="squad-chip">{t("squad.next", { fixtures: option.next_fixtures })}</span>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </div>,
    document.body,
  );
}

function ReplacementOptions({ insight, options }) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const { player, replacement_budget: budget, bank } = insight;

  if (!options || options.length === 0) {
    if (budget == null) return null;
    return (
      <div className="squad-replacement">
        <p className="squad-replacement-range">
          {t("squad.noReplacement", { budget: formatMoney(budget) })}
        </p>
      </div>
    );
  }

  return (
    <div className="squad-replacement">
      <button
        type="button"
        className="squad-replacement-toggle"
        onClick={() => setOpen(true)}
        aria-haspopup="dialog"
      >
        {t("squad.showReplacements")}
      </button>
      <span className="squad-replacement-range">
        {budget != null ? t("squad.rangeUpTo", { budget: formatMoney(budget) }) : t("squad.rangeCheaper")}
      </span>

      {open && (
        <ReplacementModal
          player={player}
          options={options}
          budget={budget}
          bank={bank}
          onClose={() => setOpen(false)}
        />
      )}
    </div>
  );
}

function SquadCheck() {
  const { lang, t, gw } = useI18n();
  const lastTeam = useRef(null); // last team that was checked, used to re-check when the language changes
  const [team, setTeam] = useState(readSaved);
  const [result, setResult] = useState(null);
  const [xp, setXp] = useState(null);
  const [xpError, setXpError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function run(value) {
    const trimmed = value.trim();
    if (!trimmed) {
      setError(t("squad.pasteFirst"));
      return;
    }

    lastTeam.current = trimmed;
    setLoading(true);
    setError(null);
    setXpError(null);

    // The two parts are independent: if one fails the other is still shown.
    const [insights, expected] = await Promise.allSettled([
      getSquadInsights(trimmed, lang),
      getSquadExpectedPoints(trimmed, lang),
    ]);

    const messageOf = (outcome) => apiErrorMessage(outcome.reason, t);

    setResult(insights.status === "fulfilled" ? insights.value : null);
    setXp(expected.status === "fulfilled" ? expected.value : null);
    if (insights.status === "fulfilled" || expected.status === "fulfilled") {
      writeSaved(trimmed);
    }
    if (insights.status === "rejected") {
      setError(messageOf(insights));
    }
    if (expected.status === "rejected" && insights.status === "fulfilled") {
      setXpError(messageOf(expected));
    }
    setLoading(false);
  }

  // Runs on first load and again when the language changes, because the texts in the results come
  // from the API in one language.
  useEffect(() => {
    const value = lastTeam.current ?? team;
    if (value.trim()) run(value);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang]);

  function handleSubmit(event) {
    event.preventDefault();
    run(team);
  }

  const windowLabel =
    result && result.window?.length
      ? t("squad.windowRange", { from: result.window[0], to: result.window[result.window.length - 1] })
      : null;

  return (
    <section className="squad-check" id="squad-check">
      <header className="squad-check-header">
        <span className="compare-eyebrow">{t("squad.eyebrow")}</span>
        <h2>{t("squad.title")}</h2>
        <p>{t("squad.intro")}</p>
      </header>

      <form className="squad-form" onSubmit={handleSubmit}>
        <input
          className="squad-input"
          type="text"
          dir="ltr" /* links and IDs are Latin text */
          value={team}
          onChange={(e) => setTeam(e.target.value)}
          placeholder="https://fantasy.premierleague.com/entry/123456/..."
          aria-label={t("squad.inputAria")}
        />
        <button className="compare-button" type="submit" disabled={loading}>
          {loading ? (
            <span className="compare-button-loading">
              <span className="compare-spinner" /> {t("squad.loading")}
            </span>
          ) : (
            t("squad.button")
          )}
        </button>
      </form>
      <p className="squad-hint">
        {t("squad.hint")}
      </p>

      {error && <p className="compare-error">{error}</p>}

      {loading && (
        <div className="compare-skeleton">
          <div className="compare-skeleton-card" />
          <div className="compare-skeleton-card" />
        </div>
      )}

      {!loading && (xp || xpError) && (
        <div className="squad-results reveal">
          {xp && <SquadXp data={xp} />}
          {xpError && <p className="compare-error">{xpError}</p>}
        </div>
      )}

      {!loading && result && (
        <div className="squad-results reveal">
          {xp && <h3 className="squad-subhead">{t("squad.reviewHeading")}</h3>}
          <p className="squad-meta">
            {t("squad.metaSquad", { gameweek: gw(result.squad_gameweek) })}
            {windowLabel ? t("squad.metaWindow", { range: windowLabel }) : ""}
          </p>

          {result.insights.length === 0 ? (
            <p className="compare-empty-hint">
              {t("squad.none")}
            </p>
          ) : (
            <div className="squad-cards">
              {result.insights.map((insight) => (
                <article
                  key={insight.type}
                  className={`squad-card ${insight.type === "another_chance" ? "chance" : "move"}`}
                >
                  <span className="squad-card-title">{insight.title}</span>
                  {insight.strength && (
                    <span className={`squad-strength squad-strength--${insight.strength}`}>
                      {t(`squad.strength.${insight.strength}`)}
                    </span>
                  )}
                  <div className="squad-card-player">
                    <PlayerPhoto
                      className="squad-photo"
                      name={insight.player.name}
                      photoUrl={insight.player.photo_url}
                    />
                    <div className="squad-card-info">
                      <strong>{insight.player.name}</strong>
                      <span>
                        {insight.player.team} · {insight.player.position} · £
                        {insight.player.price}m
                      </span>
                    </div>
                  </div>
                  <p className="squad-card-reason">{insight.reason}</p>
                  <StatChips insight={insight} />
                  <ReplacementOptions
                    insight={insight}
                    options={
                      insight.replacement_options?.length
                        ? insight.replacement_options
                        : insight.replacement
                          ? [insight.replacement]
                          : []
                    }
                  />
                </article>
              ))}
            </div>
          )}
        </div>
      )}

      {!loading && (result || xp) && <FollowBanner />}
    </section>
  );
}

export default SquadCheck;