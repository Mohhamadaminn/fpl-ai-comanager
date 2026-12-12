/* eslint-disable react-refresh/only-export-components -- one small module holds the provider and its hooks */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { convertPage, startDigitLocalizer, toLatinDigits, toPersianDigits } from "./digits.js";
import { DEFAULT_LANG, isLang, localizeGameweek, translate, translatePlural } from "./translate.js";

const STORAGE_KEY = "puckfpl-lang";

export function readLang() {
  try {
    const fromUrl = new URLSearchParams(window.location.search).get("lang");
    if (isLang(fromUrl)) return fromUrl;
  } catch {
    // no window / blocked: fall through
  }
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    return isLang(saved) ? saved : DEFAULT_LANG;
  } catch {
    return DEFAULT_LANG; // storage can be unavailable (private mode); the page works without it
  }
}

function writeLang(lang) {
  try {
    window.localStorage.setItem(STORAGE_KEY, lang);
  } catch {
    // ignore
  }
}

// Language and direction of the whole page. RTL is applied only for Persian.
export function applyLang(lang) {
  const root = document.documentElement;
  root.lang = lang;
  root.dir = lang === "fa" ? "rtl" : "ltr";
  document.title = translate(lang, "meta.title");
  document.querySelector('meta[name="description"]')?.setAttribute("content", translate(lang, "meta.description"));
}

const I18nContext = createContext(null);

export function LanguageProvider({ children }) {
  const [lang, setLangState] = useState(readLang);

  useEffect(() => {
    applyLang(lang);
    // Persian digits for the whole Persian page (see digits.js); going back to English restores Latin digits.
    if (lang === "fa") return startDigitLocalizer(document.body, toPersianDigits);
    convertPage(document.body, toLatinDigits);
    return undefined;
  }, [lang]);

  const setLang = useCallback((next) => {
    if (!isLang(next)) return;
    writeLang(next);
    setLangState(next);
  }, []);

  const value = useMemo(
    () => ({
      lang,
      dir: lang === "fa" ? "rtl" : "ltr",
      setLang,
      t: (key, params) => translate(lang, key, params),
      tp: (key, count, params) => translatePlural(lang, key, count, params),
      gw: (text) => localizeGameweek(text, lang),
    }),
    [lang, setLang],
  );

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  const value = useContext(I18nContext);
  if (!value) throw new Error("useI18n must be used inside <LanguageProvider>");
  return value;
}

// Latin-only text (team codes, prices, fixtures) keeps its own left-to-right order inside Persian sentences.
export function Ltr({ children, className }) {
  return (
    <bdi dir="ltr" className={className}>
      {children}
    </bdi>
  );
}
