import { Fragment, useState, useEffect, useCallback } from "react";
import { createPortal } from "react-dom";
import { searchPlayers, getTeams } from "../api/compare";
import { lockScroll } from "../utils/scrollLock";
import CustomSelect from "./CustomSelect";
import TeamBadge from "./TeamBadge";
import PlayerPhoto from "./PlayerPhoto";
import { photoOf } from "../utils/photo";
import { statusBadge } from "../utils/status";
import { useI18n } from "../i18n";

const POSITIONS = [
  { value: "", label: null }, // "All" is translated at render time
  { value: "GKP", label: "GKP" },
  { value: "DEF", label: "DEF" },
  { value: "MID", label: "MID" },
  { value: "FWD", label: "FWD" },
];

const SORT_VALUES = ["total_points", "form", "price", "price_asc", "selected_by_percent", "name"];

function PlayerPickerModal({ lockedPosition, excludeId, onSelect, onClose }) {
  const { t } = useI18n();
  const sorts = SORT_VALUES.map((value) => ({ value, label: t(`picker.sort.${value}`) }));
  const [search, setSearch] = useState("");
  const [position, setPosition] = useState(lockedPosition || "");
  const [team, setTeam] = useState("");
  const [sort, setSort] = useState("total_points");
  const [teams, setTeams] = useState([]);
  const [players, setPlayers] = useState([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    getTeams().then(setTeams);
  }, []);

  // Keep the page behind the modal from scrolling on touch devices.
  useEffect(() => lockScroll(), []);

  const fetchPlayers = useCallback((targetPage) => {
    setLoading(true);
    searchPlayers({ search, position, team, sort, page: targetPage })
      .then((data) => {
        const filtered = data.results.filter((p) => p.id !== excludeId);
        setPlayers((prev) => (targetPage === 1 ? filtered : [...prev, ...filtered]));
        setHasMore(data.has_more);
        setPage(targetPage);
      })
      .catch((err) => console.error("Player list fetch failed:", err))
      .finally(() => setLoading(false));
  }, [search, position, team, sort, excludeId]);

  useEffect(() => {
    const handle = setTimeout(() => fetchPlayers(1), 250);
    return () => clearTimeout(handle);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search, position, team, sort]);

  return createPortal(
    <div className="picker-overlay" onClick={onClose}>
      <div
        className="picker-modal"
        role="dialog"
        aria-modal="true"
        aria-label={t("picker.title")}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="picker-header">
          <h3>{t("picker.title")}</h3>
          <button className="picker-close" aria-label={t("common.close")} onClick={onClose}>✕</button>
        </div>

        <input
          className="picker-search"
          type="text"
          placeholder={t("picker.search")}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          autoFocus
        />

        <div className="picker-filters">
          <div className="picker-tabs">
            {POSITIONS.map((p) => (
              <button
                key={p.value}
                className={`picker-tab ${position === p.value ? "active" : ""}`}
                onClick={() => !lockedPosition && setPosition(p.value)}
                disabled={!!lockedPosition}
              >
                {p.label ?? t("picker.all")}
              </button>
            ))}
          </div>
          
          <CustomSelect
            value={team}
            onChange={setTeam}
            options={[
              { value: "", label: t("picker.allTeams") },
              ...teams.map((tm) => ({
                value: tm.id,
                label: tm.name,
                triggerLabel: tm.short_name,
                icon: <TeamBadge code={tm.code} />,
              })),
            ]}
          />

          <CustomSelect
            value={sort}
            onChange={setSort}
            options={sorts}
          />

        </div>

        {lockedPosition && (
          <p className="picker-lock-note">{t("picker.lockNote", { position: lockedPosition })}</p>
        )}

        <ul className="picker-list">
          {players.map((p, index) => {
            const badge = statusBadge(p, t);
            // Browsing one whole club: the API lists it position by position, so each position gets a heading.
            const heading = team && !position && p.position !== players[index - 1]?.position;
            return (
              <Fragment key={p.id}>
                {heading && <li className="picker-group">{t(`picker.pos.${p.position}`)}</li>}
              <li onClick={() => onSelect(p)}>
                <PlayerPhoto className="picker-list-photo" name={p.web_name} photoUrl={photoOf(p)} />
                <div className="picker-list-info">
                  <strong>{p.web_name}</strong>
                  <span>{p.team} · {p.position}</span>
                  {badge && (
                    <span
                      className={`player-status-badge player-status-badge--${badge.tone}`}
                      title={p.news || badge.label}
                    >
                      {badge.label}
                    </span>
                  )}
                </div>
                <span className="picker-list-price">£{p.price}m</span>
              </li>
              </Fragment>
            );
          })}
          {!loading && players.length === 0 && (
            <li className="picker-empty">{t("picker.empty")}</li>
          )}
        </ul>

        {hasMore && (
          <button className="picker-load-more" onClick={() => fetchPlayers(page + 1)} disabled={loading}>
            {loading ? t("picker.loading") : t("picker.loadMore")}
          </button>
        )}
      </div>
    </div>,
    document.body,
  );
}

export default PlayerPickerModal;