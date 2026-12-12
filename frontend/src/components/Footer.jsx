import {
  GITHUB_URL,
  LINKEDIN_URL,
  CONTACT_EMAIL,
} from "../config/links";
import { useI18n } from "../i18n";

function Footer() {
  const { t } = useI18n();
  const links = [
    GITHUB_URL && { label: t("footer.github"), href: GITHUB_URL },
    LINKEDIN_URL && { label: t("footer.linkedin"), href: LINKEDIN_URL },
    CONTACT_EMAIL && { label: t("footer.email"), href: `mailto:${CONTACT_EMAIL}` },
  ].filter(Boolean);

  return (
    <footer className="site-footer">
      <div className="site-footer-inner">
        <p className="site-footer-desc">
          <strong>PuckFPL</strong> — {t("footer.tagline")}
        </p>

        {links.length > 0 && (
          <div className="site-footer-links">
            {links.map((l) => (
              <a
                key={l.href}
                href={l.href}
                target="_blank"
                rel="noopener noreferrer"
              >
                {l.label}
              </a>
            ))}
          </div>
        )}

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