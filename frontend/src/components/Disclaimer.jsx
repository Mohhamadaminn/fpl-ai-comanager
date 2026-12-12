import { useI18n } from "../i18n";

const POINTS = ["p1", "p2", "p3"];

function Disclaimer() {
  const { t } = useI18n();
  return (
    <section className="disclaimer" id="disclaimer">
      <div className="disclaimer-inner">
        <img src="/logo.png" alt="PuckFPL" className="disclaimer-logo" />

        <span className="disclaimer-eyebrow">{t("disclaimer.eyebrow")}</span>

        <h2>{t("disclaimer.title")}</h2>

        <p className="disclaimer-lead">
          {t("disclaimer.leadA")} <strong>{t("disclaimer.leadStrong")}</strong>
          {t("disclaimer.leadB")}
        </p>

        <ul className="disclaimer-points">
          {POINTS.map((id) => (
            <li key={id}>
              <h3>{t(`disclaimer.${id}.title`)}</h3>
              <p>{t(`disclaimer.${id}.text`)}</p>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

export default Disclaimer;
