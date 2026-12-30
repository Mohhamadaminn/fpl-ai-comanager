// Persian digits for the Persian site. The data and the API always use Latin digits (0-9); only what the
// visitor reads is converted, and only in Persian. Pure functions, tested with `npm test`.
const PERSIAN = "۰۱۲۳۴۵۶۷۸۹";
const DECIMAL = "٫";
const ARABIC_INDIC = /[۰-۹]/g;
// A word that holds Latin letters, a currency sign, "/" or "_" is a code or a price ("£8.5m", "xGC/90",
// "ARS"): its digits stay as they are, because converting only the digits would give a half-Persian token.
const KEEPS_LATIN = /[A-Za-z£$_/@]/;

export function toPersianDigits(text) {
  return String(text).replace(/\S+/g, (word) => {
    if (!/\d/.test(word) || KEEPS_LATIN.test(word)) return word;
    // A decimal point between two digits becomes the Persian decimal separator "٫" (U+066B).
    return word.replace(/\d/g, (digit) => PERSIAN[digit]).replace(/(?<=[۰-۹])\.(?=[۰-۹])/g, DECIMAL);
  });
}

export function toLatinDigits(text) {
  return String(text)
    .replace(ARABIC_INDIC, (digit) => String(PERSIAN.indexOf(digit)))
    .replace(/٫/g, ".");
}

// Text that must never change: inputs (team IDs are typed in Latin digits), e-mail and phone links, code.
const SKIP = 'input, textarea, script, style, [data-keep-digits], a[href^="mailto:"], a[href^="tel:"]';

function convertTree(root, convert) {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const nodes = [];
  for (let node = walker.currentNode; node; node = walker.nextNode()) {
    if (node.nodeType === Node.TEXT_NODE) nodes.push(node);
  }
  for (const node of nodes) convertTextNode(node, convert);
}

function convertTextNode(node, convert) {
  const parent = node.parentElement;
  if (!parent || parent.closest(SKIP)) return;
  const next = convert(node.nodeValue);
  if (next !== node.nodeValue) node.nodeValue = next;
}

// One pass over the page (used when going back to English).
export function convertPage(root, convert) {
  convertTree(root, convert);
}

// Converts what is on the page now and everything React renders or changes afterwards, so every number
// (scores, prices, API texts, chart labels) follows the same rule without each component doing it.
// Returns a function that stops it.
export function startDigitLocalizer(root, convert) {
  convertTree(root, convert);
  const observer = new MutationObserver((records) => {
    for (const record of records) {
      if (record.type === "characterData") {
        convertTextNode(record.target, convert);
      } else {
        record.addedNodes.forEach((added) => {
          if (added.nodeType === Node.TEXT_NODE) convertTextNode(added, convert);
          else if (added.nodeType === Node.ELEMENT_NODE) convertTree(added, convert);
        });
      }
    }
  });
  observer.observe(root, { childList: true, subtree: true, characterData: true });
  return () => observer.disconnect();
}
