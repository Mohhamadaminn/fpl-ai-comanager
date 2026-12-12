import { useState } from "react";
import { useI18n } from "../i18n";
import {
  Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  ResponsiveContainer, Tooltip,
} from "recharts";

const COLOR_A = "var(--accent)";
const COLOR_B = "var(--side-b)";

// Below this chart width the axis labels are wrapped onto two lines and the radar is drawn
// smaller, so long labels such as "Defensive Actions" are not cut off at the edge of the chart.
// (An unwrapped "Defensive Actions" needs roughly 150px on the left of the radar plus its radius.)
const NARROW_CHART_PX = 640;

// One axis label. On a narrow chart it is wrapped onto several lines. Hovering (or tapping, on touch
// screens) a label makes it the "active" one, so the chart can show what that field means.
function AxisTick({ x, y, textAnchor, payload, narrow, active, onActive }) {
  const label = String(payload.value);
  const words = narrow ? label.split(" ") : [label];
  const isActive = active === label;
  return (
    <text
      x={x}
      y={y}
      textAnchor={textAnchor}
      fill={isActive ? "var(--accent)" : "var(--text)"}
      fontSize={narrow ? 12 : 13}
      style={{ cursor: "help" }}
      onMouseEnter={() => onActive(label)}
      onMouseLeave={() => onActive(null)}
      onClick={() => onActive(isActive ? null : label)}
    >
      {words.map((word, i) => (
        <tspan key={i} x={x} dy={i === 0 ? `${0.35 - (words.length - 1) * 0.55}em` : "1.1em"}>
          {word}
        </tspan>
      ))}
    </text>
  );
}

// Our own legend instead of recharts' <Legend />: recharts sorts legend items alphabetically by
// default, so the names could end up in the opposite order to the stat table below. Here the order
// is always Player A (left) then Player B (right), the same as the cards and the table.
function RadarLegend({ nameA, nameB }) {
  const item = { display: "inline-flex", alignItems: "center", gap: 6, fontSize: 16 };
  const dot = (color) => ({
    width: 12, height: 12, borderRadius: 2, background: color, display: "inline-block",
  });
  return (
    <div
      style={{ display: "flex", justifyContent: "center", gap: 20, flexWrap: "wrap", marginTop: 4 }}
    >
      <span style={{ ...item, color: COLOR_A }}>
        <i style={dot(COLOR_A)} />
        {nameA}
      </span>
      <span style={{ ...item, color: COLOR_B }}>
        <i style={dot(COLOR_B)} />
        {nameB}
      </span>
    </div>
  );
}

function ComparisonRadar({ playerA, playerB }) {
  const { t } = useI18n();
  const [narrow, setNarrow] = useState(false);
  const [active, setActive] = useState(null); // label of the axis the user is pointing at
  const keys = Object.keys(playerA.breakdown);

  // Series use fixed keys instead of player names: names can collide (two players
  // with the same web name) or contain dots (e.g. "J.Timber"), which recharts may
  // treat as a nested path when used as a dataKey.
  const sameName = playerA.name === playerB.name;
  const nameA = sameName ? `${playerA.name} (${playerA.team})` : playerA.name;
  const nameB = sameName ? `${playerB.name} (${playerB.team})` : playerB.name;

  const data = keys.map((key) => ({
    metric: playerA.breakdown[key].label || key,
    a: playerA.breakdown[key].score ?? 0,
    b: playerB.breakdown[key].score ?? 0,
  }));
  // label -> short plain-English meaning (comes from the API as breakdown[key].description)
  const descriptions = Object.fromEntries(
    keys.map((key) => [playerA.breakdown[key].label || key, playerA.breakdown[key].description]),
  );

  return (
    <>
      {/* The chart itself always stays left-to-right; only the caption below follows the page direction. */}
      <div dir="ltr">
      <ResponsiveContainer
        width="100%"
        height={340}
        onResize={(width) => setNarrow(width < NARROW_CHART_PX)}
      >
        <RadarChart data={data} outerRadius={narrow ? "72%" : "76%"}>
          <PolarGrid stroke="var(--border)" />
          <PolarAngleAxis
            dataKey="metric"
            tick={(props) => (
              <AxisTick {...props} narrow={narrow} active={active} onActive={setActive} />
            )}
          />
          <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
          <Radar
            name={nameA}
            dataKey="a"
            stroke={COLOR_A}
            fill={COLOR_A}
            fillOpacity={0.3}
          />
          <Radar
            name={nameB}
            dataKey="b"
            stroke={COLOR_B}
            fill={COLOR_B}
            fillOpacity={0.25}
          />
          <Tooltip />
        </RadarChart>
      </ResponsiveContainer>
      <RadarLegend nameA={nameA} nameB={nameB} />
      </div>
      <p className="radar-caption">
        {active && descriptions[active] ? (
          <>
            <strong>{active}:</strong> {descriptions[active]}
          </>
        ) : (
          t("radar.hint")
        )}
      </p>
    </>
  );
}

export default ComparisonRadar;