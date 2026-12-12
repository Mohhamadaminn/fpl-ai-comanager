// Turns a failed API call into a message in the selected language.
// The backend already localizes its own `error` text (the request carries `lang`); everything
// else (rate limit, timeout, no connection) is worded here.
export function apiErrorMessage(error, t) {
  const status = error?.response?.status;
  const text = error?.response?.data?.error;
  if (typeof text === "string" && text) return text;
  if (status === 429) return t("common.rateLimited");
  if (status === 504 || error?.code === "ECONNABORTED") return t("common.timeout");
  if (!error?.response) return t("common.network");
  return t("common.somethingWrong");
}
