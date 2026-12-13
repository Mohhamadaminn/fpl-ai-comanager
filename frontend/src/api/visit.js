import apiClient from "./client";

const SENT_KEY = "fpl-visit-sent";

// Tells the server once per browser session that the site was opened (a plain counter, no IDs are
// sent or stored). It must never get in the way of the page, so every failure is ignored.
export function trackVisit() {
  try {
    if (window.sessionStorage.getItem(SENT_KEY)) return;
    window.sessionStorage.setItem(SENT_KEY, "1");
  } catch {
    // Storage can be blocked: then the visit is counted on every page load, which is acceptable.
  }
  apiClient.post("/visit/").catch(() => {});
}

// Counts a click on the "follow us on Instagram" banner (a plain counter, nothing identifying is sent).
export function trackFollowClick() {
  apiClient.post("/follow-click/").catch(() => {});
}
