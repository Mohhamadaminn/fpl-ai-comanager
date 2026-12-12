"""Text localization for the website API (English / Persian).

One catalog (web_text.MESSAGES), one lookup function. English is the default and the fallback, so an
unknown language or a missing Persian entry never breaks a response. Only the wording changes: keys,
numbers and response shapes are the same in every language.

The Telegram bot keeps its own catalog (apps/notifications/translations.py); this module is the shared
structure the bot can adopt later (same {key: {"en", "fa"}} shape, same fallback rule).
"""
from .web_text import MESSAGES

DEFAULT_LANG = "en"
LANGS = ("en", "fa")


def normalize_lang(lang):
    return lang if lang in LANGS else DEFAULT_LANG


def tr(key: str, lang: str = DEFAULT_LANG, **params) -> str:
    """Text for `key` in `lang` (English when that language has no entry); `params` fill {placeholders}."""
    entry = MESSAGES[key]
    text = entry.get(normalize_lang(lang)) or entry[DEFAULT_LANG]
    return text.format(**params) if params else text


def tr_plural(key: str, count: int, lang: str = DEFAULT_LANG, **params) -> str:
    """`key_one` for exactly 1, otherwise `key_other` (Persian simply has the same text for both)."""
    return tr(f"{key}_{'one' if count == 1 else 'other'}", lang, n=count, **params)


def join_and(parts, lang: str = DEFAULT_LANG) -> str:
    return (" و " if normalize_lang(lang) == "fa" else " and ").join(parts)


class LocalizedError(ValueError):
    """A ValueError whose message exists in several languages.

    `str(error)` is the English text, so every existing `except ValueError` and every caller that shows
    the message keeps working unchanged; a view that knows the request language calls
    error_message(error, lang) instead."""

    def __init__(self, key: str, **params):
        self.key = key
        self.params = params
        super().__init__(tr(key, DEFAULT_LANG, **params))


def error_message(error: Exception, lang: str = DEFAULT_LANG) -> str:
    if isinstance(error, LocalizedError):
        return tr(error.key, lang, **error.params)
    return str(error)
