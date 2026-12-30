// Run with: npm test   (Node's built-in test runner, no extra dependency)
import test from "node:test";
import assert from "node:assert/strict";
import en from "./en.js";
import fa from "./fa.js";
import { toLatinDigits, toPersianDigits } from "./digits.js";
import { localizeGameweek, translate, translatePlural } from "./translate.js";

const placeholders = (text) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(",");

test("both languages have exactly the same keys", () => {
  assert.deepEqual(Object.keys(fa).sort(), Object.keys(en).sort());
});

test("placeholders match between languages", () => {
  for (const key of Object.keys(en)) {
    assert.equal(placeholders(fa[key]), placeholders(en[key]), key);
  }
});

test("no empty texts, Persian digits or Persian text left in English", () => {
  for (const key of Object.keys(en)) {
    assert.ok(en[key].trim() && fa[key].trim(), key);
    assert.doesNotMatch(fa[key], /[۰-۹٠-٩]/, `${key}: use Latin digits`);
    assert.doesNotMatch(en[key], /[؀-ۿ]/, `${key}: Persian in the English catalog`);
  }
});

test("Persian entries contain Persian (except brand-only and symbol entries)", () => {
  const exempt = new Set(["meta.title", "compare.vs"]);
  for (const key of Object.keys(fa)) {
    if (!exempt.has(key)) assert.match(fa[key], /[؀-ۿ]/, key);
  }
});

test("translate falls back to English, then to the key", () => {
  assert.equal(translate("de", "nav.home"), "Home");
  assert.equal(translate("fa", "missing.key"), "missing.key");
});

test("latin values are isolated inside Persian text only", () => {
  assert.equal(translate("en", "squad.replacementsFor", { name: "Saka" }), "Replacements for Saka");
  assert.equal(translate("fa", "squad.replacementsFor", { name: "Saka" }), "جایگزین‌های \u2066Saka\u2069");
});

test("English plurals", () => {
  assert.equal(translatePlural("en", "compare.close", 1), "Too close to call: the scores are only 1 point apart.");
  assert.equal(translatePlural("en", "compare.close", 3), "Too close to call: the scores are only 3 points apart.");
});

test("gameweek labels from the API", () => {
  assert.equal(localizeGameweek("Gameweek 15", "en"), "Gameweek 15");
  assert.equal(localizeGameweek("Gameweek 15", "fa"), "گیم‌ویک 15");
  assert.equal(localizeGameweek("Gameweeks 15-17", "fa"), "گیم‌ویک‌های 15-17");
});

test("the top-tier label matches what the API sends", () => {
  assert.equal(en["squad.tierTop"], "Top pick");
  assert.equal(fa["squad.tierTop"], "بهترین گزینه");
});

test("Persian pages show Persian digits, English pages keep Latin digits", () => {
  assert.equal(translate("fa", "xp.games", { n: 2 }), "\u2066۲\u2069 بازی");
  assert.equal(translate("en", "xp.games", { n: 2 }), "2 games");
});

test("toPersianDigits converts numbers and decimals", () => {
  assert.equal(toPersianDigits("31 امتیاز (5 بازی)"), "۳۱ امتیاز (۵ بازی)");
  assert.equal(toPersianDigits("0.54 و 12.5%"), "۰٫۵۴ و ۱۲٫۵%");
  assert.equal(toPersianDigits("گیم‌ویک‌های 15-17"), "گیم‌ویک‌های ۱۵-۱۷");
});

test("codes, prices and names keep their Latin digits", () => {
  assert.equal(toPersianDigits("£8.5m"), "£8.5m");
  assert.equal(toPersianDigits("0.9 xGC/90"), "۰٫۹ xGC/90");
  assert.equal(toPersianDigits("xGC/90"), "xGC/90");
  assert.equal(toPersianDigits("https://fpl.com/entry/123"), "https://fpl.com/entry/123");
});

test("a full stop that ends a sentence is not turned into a decimal separator", () => {
  assert.equal(toPersianDigits("در گیم‌ویک 5. بعد"), "در گیم‌ویک ۵. بعد");
  assert.equal(toPersianDigits("1.09"), "۱٫۰۹");
});

test("toLatinDigits is the exact reverse", () => {
  const original = "31 امتیاز، 0.54 و 12.5% در گیم‌ویک 15-17";
  assert.equal(toLatinDigits(toPersianDigits(original)), original);
});
