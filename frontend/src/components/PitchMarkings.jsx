// Pitch lines drawn in perspective, as seen from behind the far goal line: the far end (top) is
// narrow, the halfway line (bottom) is wide. Stretched over the whole field with
// preserveAspectRatio="none", so the shapes follow the field's size; strokes keep a constant width.
// Colours come from the theme (--accent), so the lines match the rest of the site.
const FAR = { stopColor: "var(--accent)", stopOpacity: 0.2 };
const NEAR = { stopColor: "var(--accent)", stopOpacity: 0.55 };

function PitchMarkings() {
  return (
    <svg className="pitch-lines" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="pitch-line" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="100">
          <stop offset="0" style={FAR} />
          <stop offset="1" style={NEAR} />
        </linearGradient>
        <linearGradient id="pitch-floor" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="100">
          <stop offset="0" style={{ stopColor: "var(--accent)", stopOpacity: 0 }} />
          <stop offset="1" style={{ stopColor: "var(--accent)", stopOpacity: 0.09 }} />
        </linearGradient>
      </defs>

      {/* the playing surface */}
      <path d="M18 2 L82 2 L99.5 98 L0.5 98 Z" fill="url(#pitch-floor)" stroke="none" />
      {/* touchlines and the far goal line */}
      <path className="pitch-line" d="M0.5 98 L18 2 L82 2 L99.5 98" />
      {/* penalty area, goal area, penalty arc and spot */}
      <path className="pitch-line" d="M30.8 2 L28.6 22 L71.4 22 L69.2 2" />
      <path className="pitch-line" d="M41 2 L40.6 11 L59.4 11 L59 2" />
      <path className="pitch-line" d="M42.9 22 A7.5 3.4 0 0 0 57.1 22" />
      <ellipse className="pitch-spot" cx="50" cy="15" rx="0.7" ry="0.45" />
      {/* halfway line and centre circle (the near edge of the field) */}
      <path className="pitch-line pitch-line--strong" d="M0.5 98 L99.5 98" />
      <path className="pitch-line" d="M33 98 A17 9 0 0 1 67 98" />
      <ellipse className="pitch-spot" cx="50" cy="98" rx="0.8" ry="0.5" />
    </svg>
  );
}

export default PitchMarkings;
