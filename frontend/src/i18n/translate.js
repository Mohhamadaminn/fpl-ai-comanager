// Pure translation helpers (no React), so they can be tested with plain `node --test`.
import en from "./en.js";
import fa from "./fa.js";
import { toPersianDigits } from "./digits.js";

export const LANGS = ["fa", "en"];
export const DEFAULT_LANG = "fa";

const CATALOGS = { en, fa };
const ARABIC_SCRIPT = /[؀-ۿ]/;
const LRI = "⁦"; // left-to-right isolate
const PDI = "⁩"; // pop directional isolate

export function isLang(value) {
  return value === "fa" || value === "en";
}

// Latin values (player names, team codes, prices, ranges) placed inside a Persian sentence are wrapped in
// an isolate, so the surrounding right-to-left text can not reorder them. Persian values are left alone.
function isolate(value, lang) {
  const text = String(value);
  return lang === "fa" && text && !ARABIC_SCRIPT.test(text) ? `${LRI}${text}${PDI}` : text;
}

export function translate(lang, key, params) {
  const text = CATALOGS[lang]?.[key] ?? CATALOGS.en[key];
  if (text === undefined) return key;
  const filled = params
    ? text.replace(/\{(\w+)\}/g, (match, name) => (name in params ? isolate(params[name], lang) : match))
    : text;
  return lang === "fa" ? toPersianDigits(filled) : filled; // numbers are written with Persian digits
}

// `key_one` for exactly 1, otherwise `key_other` (Persian has the same text for both).
export function translatePlural(lang, key, count, params) {
  return translate(lang, `${key}_${count === 1 ? "one" : "other"}`, { n: count, ...params });
}

// "Gameweek 15" / "Gameweeks 15-17" come from the FPL data in English; only the label is localized.
export function localizeGameweek(text, lang) {
  if (lang !== "fa" || typeof text !== "string") return text;
  return text
    .replace(/Gameweeks\s+/g, "گیم‌ویک‌های ")
    .replace(/Gameweek\s+/g, "گیم‌ویک ");
}

export function catalog(lang) {
  return CATALOGS[lang];
}
