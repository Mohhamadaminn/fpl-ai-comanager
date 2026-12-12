import { useState } from "react";
import { scrollToId } from "../utils/scroll";
import { TELEGRAM_BOT_URL } from "../config/links";
import { useI18n } from "../i18n";

// Language names are written in their own language and never translated.
const LANG_OPTIONS = [
  { code: "fa", label: "فارسی" },
  { code: "en", label: "English" },
];

function LanguageToggle() {
  const { lang, setLang, t } = useI18n();
  const index = LANG_OPTIONS.findIndex((o) => o.code === lang);

  return (
    // Always drawn left-to-right (فارسی | English) so the control never jumps when the page direction flips.
    <div className="lang-toggle" role="group" aria-label={t("lang.label")} dir="ltr" data-active={index}>
      <span className="lang-toggle-thumb" aria-hidden="true" />
      {LANG_OPTIONS.map((option) => (
        <button
          key={option.code}
          type="button"
          lang={option.code}
          className={option.code === lang ? "active" : ""}
          aria-pressed={option.code === lang}
          onClick={() => setLang(option.code)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

function Header() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { t } = useI18n();

  const handleNavClick = (id) => {
    setMenuOpen(false);
    scrollToId(id);
  };

  const item = (id, label) => (
    <button onClick={() => handleNavClick(id)}>{label}</button>
  );

  return (
    <header className="site-header">
      <div className="site-header-inner">
        <button className="site-logo" onClick={() => scrollToId("top")}>
          <img src="/logo.png" alt="PuckFPL" className="site-logo-img" width="112" height="38" />
        </button>

        <nav className={`site-nav ${menuOpen ? "open" : ""}`}>
          {item("top", t("nav.home"))}
          {item("compare", t("nav.compare"))}
          {item("squad-check", t("nav.squad"))}
          {/* Hidden while the Telegram bot is disabled; shows again once TELEGRAM_BOT_URL is set. */}
          {TELEGRAM_BOT_URL && (
            <button onClick={() => handleNavClick("telegram")}>{t("nav.telegram")}</button>
          )}
        </nav>

        <div className="site-header-tools">
          <LanguageToggle />
          <button
            className={`site-nav-toggle ${menuOpen ? "open" : ""}`}
            aria-label={t("nav.toggle")}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((v) => !v)}
          >
            <span />
            <span />
            <span />
          </button>
        </div>
      </div>
    </header>
  );
}

export default Header;
