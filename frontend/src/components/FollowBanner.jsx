import { INSTAGRAM_HANDLE, INSTAGRAM_URL } from "../config/links";
import { trackFollowClick } from "../api/visit";
import { Ltr, useI18n } from "../i18n";
import { SocialIcon } from "./SocialLinks";

// Shown under a finished result (the moment the visitor has just seen the value of the site).
// Hidden until INSTAGRAM_URL is set in config/links.js.
function FollowBanner() {
  const { t } = useI18n();
  if (!INSTAGRAM_URL) return null;

  return (
    <aside className="follow-banner">
      <span className="follow-banner-icon">
        <SocialIcon id="instagram" size={22} />
      </span>
      <p className="follow-banner-text">{t("follow.text")}</p>
      <a
        className="follow-banner-button"
        href={INSTAGRAM_URL}
        target="_blank"
        rel="noopener noreferrer"
        onClick={trackFollowClick}
      >
        {t("follow.button")} <Ltr>@{INSTAGRAM_HANDLE}</Ltr>
      </a>
    </aside>
  );
}

export default FollowBanner;
