import { useEffect, useRef, useState } from "react";
import PlayerPhoto from "./PlayerPhoto";
import PitchMarkings from "./PitchMarkings";
import { statusBadge } from "../utils/status";
import { useI18n } from "../i18n";

const ROWS = ["GKP", "DEF", "MID", "FWD"];

function fixtureText(fixtures, t) {
  if (!fixtures.length) return t("xp.noGame");
  if (fixtures.length > 1) return t("xp.games", { n: fixtures.length });
  const [f] = fixtures;
  return `${f.opponent} (${f.home ? "H" : "A"})`;
}

function PitchPlayer({ player, selected, onSelect }) {
  const { t } = useI18n();
  const { verdict } = player;
  const badge = statusBadge(player, t);

  return (
    <button
      type="button"
      className={`pp pp--${verdict.tone}${player.is_captain ? " pp--captain" : ""}${selected ? " pp--selected" : ""}`}
      aria-pressed={selected}
      aria-label={t("xp.playerAria", { name: player.name, label: verdict.label })}
      onClick={() => onSelect(player.id)}
    >
      <span className="pp-shirt">
        <PlayerPhoto className="pp-photo" name={player.name} photoUrl={player.photo_url} />
        {player.is_captain && <span className="pp-armband">C</span>}
        {player.is_vice_captain && <span className="pp-armband pp-armband--vice">V</span>}
        {badge && <span className={`pp-status pp-status--${badge.tone}`}>!</span>}
      </span>
      <span className="pp-plate">
        <strong>{player.name}</strong>
        <small>{fixtureText(player.fixtures, t)}</small>
      </span>
      <span className={`pp-verdict pp-verdict--${verdict.tone}`}>{verdict.label}</span>
    </button>
  );
}

// Ownership tag from the API: how widely the player is owned across all FPL managers.
const OWNERSHIP_TAGS = ["template", "medium", "differential"];

function PlayerDetail({ player, onClose, innerRef }) {
  const { t } = useI18n();
  const { verdict } = player;
  const badge = statusBadge(player, t);
  const fixtures = player.fixtures.length
    ? player.fixtures.map((f) => `${f.opponent} (${f.home ? "H" : "A"})`).join(" + ")
    : t("xp.noGameThisWeek");

  return (
    <section className="pd" ref={innerRef} tabIndex={-1} aria-label={t("xp.detailsAria", { name: player.name })}>
      <div className="pd-head">
        <PlayerPhoto className="pd-photo" name={player.name} photoUrl={player.photo_url} />
        <div className="pd-title">
          <strong>{player.name}</strong>
          <span>
            {player.team} · {player.position} · £{player.price}m
          </span>
          <span>{fixtures}</span>
        </div>
        <span className={`pp-verdict pp-verdict--${verdict.tone} pd-verdict`}>{verdict.label}</span>
      </div>

      <p className="pd-note">{verdict.note}</p>

      <div className="pd-tags">
        {badge && <span className={`player-status-badge player-status-badge--${badge.tone}`}>{badge.label}</span>}
        {player.faces_top_team && <span className="pd-tag">{t("xp.topSide")}</span>}
        {player.premium && <span className="pd-tag pd-tag--prime">{t("xp.premium")}</span>}
        {OWNERSHIP_TAGS.includes(player.ownership_tag) && (
          <span className={`pd-tag pd-tag--${player.ownership_tag}`}>{t(`xp.own.${player.ownership_tag}`)}</span>
        )}
        {player.low_data && <span className="pd-tag">{t("xp.fewGames")}</span>}
      </div>

      {player.recent_points.length > 0 && (
        <div className="pd-recent">
          <span>{t("xp.last", { n: player.recent_points.length })}</span>
          <ul>
            {player.recent_points.map((points, index) => (
              <li key={index}>{points}</li>
            ))}
          </ul>
        </div>
      )}

      <button type="button" className="pd-back" onClick={onClose}>
        {t("xp.back")}
      </button>
    </section>
  );
}

function CaptainCard({ captain, onSelect }) {
  const { lang, t } = useI18n();
  const { player, vice, reasons, alternatives = [] } = captain;

  return (
    <section className="cap-card" aria-label={t("xp.captainAria")}>
      <PlayerPhoto className="cap-photo" name={player.name} photoUrl={player.photo_url} />
      <div className="cap-info">
        <span className="cap-label">{t("xp.captain")}</span>
        <strong className="cap-name">{player.name}</strong>
        {reasons.length > 0 && (
          <ul className="cap-reasons">
            {reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        )}
      </div>

      {(alternatives.length > 0 || vice) && (
        <p className="cap-also">
          {t("xp.alsoConsider")}{" "}
          {[...alternatives, ...(vice && !alternatives.some((a) => a.id === vice.id) ? [vice] : [])]
            .slice(0, 3)
            .map((option, index) => (
              <span key={option.id}>
                {index > 0 && (lang === "fa" ? "، " : ", ")}
                <button type="button" className="cap-link" onClick={() => onSelect(option.id)}>
                  {option.name}
                </button>
              </span>
            ))}
          . {t("xp.armband")}
        </p>
      )}
    </section>
  );
}

function SquadXp({ data }) {
  const { t, gw } = useI18n();
  const [selectedId, setSelectedId] = useState(null);
  const detailRef = useRef(null);
  const pitchRef = useRef(null);
  const { xi_estimate: estimate } = data;
  const rows = ROWS.map((position) => data.starting_xi.filter((p) => p.position === position));
  const selected = [...data.starting_xi, ...data.bench].find((p) => p.id === selectedId) || null;

  const behaviour = () =>
    window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";

  // Picking a player takes the page straight to his details instead of leaving them below the fold.
  useEffect(() => {
    if (selectedId === null) return;
    detailRef.current?.scrollIntoView({ behavior: behaviour(), block: "center" });
    detailRef.current?.focus({ preventScroll: true });
  }, [selectedId]);

  const select = (id) => setSelectedId(id);
  const close = () => {
    setSelectedId(null);
    pitchRef.current?.scrollIntoView({ behavior: behaviour(), block: "center" });
  };

  return (
    <section className="squad-xp" aria-label={t("xp.aria")}>
      <header className="squad-xp-header">
        <h3>{t("xp.title", { gameweek: gw(data.gameweek.name) })}</h3>
        <p>{t("xp.intro")}</p>
      </header>

      <div className="pitch" ref={pitchRef}>
        <div className="pitch-field">
          <PitchMarkings />
          <img className="pitch-watermark" src="/logo.png" alt="" aria-hidden="true" draggable="false" />
          {data.formation && <span className="pitch-formation">{data.formation}</span>}
          <div className="pitch-rows">
            {rows.map(
              (players, index) =>
                players.length > 0 && (
                  <div className={`pitch-row pitch-row--${ROWS[index]}`} key={ROWS[index]}>
                    {players.map((player) => (
                      <PitchPlayer
                        key={player.id}
                        player={player}
                        selected={player.id === selectedId}
                        onSelect={select}
                      />
                    ))}
                  </div>
                ),
            )}
          </div>
        </div>

        {data.bench.length > 0 && (
          <div className="bench">
            <span className="bench-title">{t("xp.bench")}</span>
            <div className="bench-row">
              {data.bench.map((player) => (
                <PitchPlayer
                  key={player.id}
                  player={player}
                  selected={player.id === selectedId}
                  onSelect={select}
                />
              ))}
            </div>
          </div>
        )}
      </div>

      {estimate && (
        <div className="xp-total">
          <span>{t("xp.estimate")}</span>
          <strong>
            {t("xp.estimateRange", { low: estimate.low, high: estimate.high })}
          </strong>
          <small>{estimate.includes_captain ? `${t("xp.captainTwice")} ` : ""}{t("xp.swing")}</small>
        </div>
      )}

      {selected && <PlayerDetail player={selected} onClose={close} innerRef={detailRef} />}

      {data.recommended_captain && <CaptainCard captain={data.recommended_captain} onSelect={select} />}
      {!data.recommended_captain && data.captain_note && <p className="cap-note">{data.captain_note}</p>}

      <p className="xp-footnote">
        {t("xp.footnote", { note: data.lineup_note, n: data.data_through_gameweek })}
      </p>
    </section>
  );
}

export default SquadXp;
