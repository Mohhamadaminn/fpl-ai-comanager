import {
  GITHUB_URL,
  LINKEDIN_URL,
  CONTACT_EMAIL,
  INSTAGRAM_URL,
} from "../config/links";
import { useI18n } from "../i18n";
import SocialLinks from "./SocialLinks";

function Footer() {
  const { t } = useI18n();
  const links = [
    INSTAGRAM_URL && { id: "instagram", label: t("footer.instagram"), href: INSTAGRAM_URL },
    GITHUB_URL && { id: "github", label: t("footer.github"), href: GITHUB_URL },
    LINKEDIN_URL && { id: "linkedin", label: t("footer.linkedin"), href: LINKEDIN_URL },
    CONTACT_EMAIL && { id: "email", label: t("footer.email"), href: `mailto:${CONTACT_EMAIL}` },
  ].filter(Boolean);

  return (
    <footer className="site-footer">
      <div className="site-footer-inner">
        <p className="site-footer-desc">
          <strong>PuckFPL</strong> — {t("footer.tagline")}
        </p>

        {links.length > 0 && <SocialLinks links={links} />}

        <p className="site-footer-sub">
          {t("footer.notAffiliated")}
        </p>

        <p className="site-footer-disclaimer">
          {t("footer.legal")}
        </p>
      </div>
    </footer>
  );
}

export default Footer;