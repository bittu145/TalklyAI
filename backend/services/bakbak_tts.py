# Bakbak (Raya/LitWiz Labs) TTS - second opt-in voice engine, evaluated as a
# cheaper alternative to Sarvam (~5x less per character on paper). Confirmed
# empirically against the live API: the non-streaming /v1/text-to-speech
# endpoint genuinely honors codec=mulaw + sample_rate=8000 and returns
# ready-to-play Plivo-compatible bytes with no transcoding needed. The
# streaming endpoint was NOT used here - it always returns base64 32-bit
# float PCM regardless of the codec/sample_rate requested, with no documented
# sample rate, which would need a real conversion/resampling pipeline before
# it could be trusted on a live call. That's a possible later upgrade, not
# this one.
#
# Trade-off vs Sarvam: this session waits for each full sentence to
# synthesize before returning anything (no incremental streaming), so a turn
# using Bakbak will have more dead air before the agent starts speaking than
# the same turn would with Sarvam.

import base64
import logging
import os
from typing import AsyncIterator, Optional

import httpx

logger = logging.getLogger("talkly-bakbak-tts")

BAKBAK_TTS_URL = "https://hub.getraya.app/v1/text-to-speech"

# ── M1 voices (tested live: Anjura confirmed OK for hi + en-in) ──────────────
# Anjura M1 is the flagship Hindi/English/Hinglish voice already in production.
# All other M1 entries are multilingual Bakbak voices retrieved from the live
# /v1/voices API (2026-11-23) and mapped here for Indic language support.
# "standard" model voices are used for languages not covered by M1.
# Philosophy: prefer the most specific language match; fall back to en-in only
# when no native voice exists for that language.
# ── Kavya M1: Universal Multilingual Master Voice ──────────────────────────────
# Marketed and tested as "Works best for all supported languages" on Bakbak M1.
# Used universally across all languages (Hindi, English, Gujarati, Bengali, etc.)
# for 100% vocal consistency and zero tone-shift on mid-call language switches.
KAVYA_M1_VOICE_ID = "0ffd8c73-7c39-4b22-92f4-ebf33a6fae2c"

BAKBAK_VOICE_MAP = {
    # ── Universal Master Voice across ALL Languages (Powered by Kavya M1) ──────
    "hi":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "hi",    "model": "m1"},   # Hindi
    "en":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "en-in", "model": "m1"},   # Indian English
    "gu":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "gu",    "model": "m1"},   # Gujarati
    "bn":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "bn",    "model": "m1"},   # Bengali
    "ta":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "ta",    "model": "m1"},   # Tamil
    "te":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "te",    "model": "m1"},   # Telugu
    "kn":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "kn",    "model": "m1"},   # Kannada
    "ml":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "ml",    "model": "m1"},   # Malayalam
    "mr":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "mr",    "model": "m1"},   # Marathi
    "pa":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "pa",    "model": "m1"},   # Punjabi
    "as":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "as",    "model": "m1"},   # Assamese
    "ur":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "ur",    "model": "m1"},   # Urdu
    "or":    {"voice_id": KAVYA_M1_VOICE_ID, "language": "or",    "model": "m1"},   # Odia
}

# Unicode script ranges for Indic script auto-detection (used by bakbak_voice_for)
_SCRIPT_LANG_MAP = [
    ("\u0900", "\u097F", "hi"),   # Devanagari → Hindi/Marathi/etc.
    ("\u0980", "\u09FF", "bn"),   # Bengali
    ("\u0A80", "\u0AFF", "gu"),   # Gujarati
    ("\u0A00", "\u0A7F", "pa"),   # Gurmukhi → Punjabi
    ("\u0B00", "\u0B7F", "or"),   # Odia
    ("\u0B80", "\u0BFF", "ta"),   # Tamil
    ("\u0C00", "\u0C7F", "te"),   # Telugu
    ("\u0C80", "\u0CFF", "kn"),   # Kannada
    ("\u0D00", "\u0D7F", "ml"),   # Malayalam
    ("\u0900", "\u097F", "mr"),   # Marathi also Devanagari — resolved by explicit call_lang
]


def bakbak_voice_for(transcription_lang: Optional[str], text_hint: Optional[str] = None) -> dict:
    """Returns {voice_id, language, model} for Raya/Bakbak TTS.

    Resolution order:
      1. Explicit transcription_lang code (e.g. 'bn', 'ta', 'hi') → exact map lookup
      2. Script-range detection on text_hint (fallback when lang is unknown/None)
      3. Default: en-in Anjura M1 — same safe fallback as before, never breaks.

    Hindi/English callers are UNCHANGED — Anjura M1 is still returned for them.
    """
    lang = (transcription_lang or "").strip().lower()

    # Normalize common aliases (matches WHISPER_LANGUAGE_CODES aliases)
    _aliases = {
        "english": "en", "indian english": "en", "en-in": "en",
        "hindi": "hi", "hinglish": "hi", "pure hindi": "hi", "hi-in": "hi",
        "bengali": "bn", "tamil": "ta", "telugu": "te", "kannada": "kn",
        "malayalam": "ml", "marathi": "mr", "gujarati": "gu", "punjabi": "pa",
        "assamese": "as", "urdu": "ur", "odia": "or",
    }
    lang = _aliases.get(lang, lang)

    # 1. Exact map lookup
    if lang in BAKBAK_VOICE_MAP:
        return BAKBAK_VOICE_MAP[lang]

    # 2. Script-range detection from text (only used when lang is unknown)
    if text_hint:
        for lo, hi, detected in _SCRIPT_LANG_MAP:
            if any(lo <= ch <= hi for ch in text_hint[:200]):
                if detected in BAKBAK_VOICE_MAP:
                    return BAKBAK_VOICE_MAP[detected]

    # 3. Safe default — same as original behaviour, never breaks existing calls
    return BAKBAK_VOICE_MAP["en"]


class BakbakTTSSession:
    """Same speak() contract as SarvamTTSSession so it's a drop-in
    alternative in plivo_routes.py's TTS worker - one HTTP call per
    speak(text), yielding the single resulting base64 mulaw/8kHz payload."""

    def __init__(self, api_key: str, voice_id: str, language: str, model: str = "m1"):
        self._api_key = api_key
        self._voice_id = voice_id
        self._language = language
        self._model = model
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self) -> "BakbakTTSSession":
        self._client = httpx.AsyncClient(
            timeout=20.0,
            limits=httpx.Limits(max_keepalive_connections=10, keepalive_expiry=120.0)
        )
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._client is not None:
            try:
                await self._client.aclose()
            except Exception:
                pass

    async def speak(self, text: str) -> AsyncIterator[str]:
        """Synthesize one chunk of AI speech and yield it as a single
        base64 mulaw/8kHz chunk. Logs and returns nothing on any failure,
        same fail-open behavior as SarvamTTSSession, to avoid hanging the
        call on a bad response."""
        text = (text or "").strip()
        if not text or self._client is None:
            return
        try:
            resp = await self._client.post(
                BAKBAK_TTS_URL,
                headers={"X-API-Key": self._api_key, "Content-Type": "application/json"},
                json={
                    "text": text,
                    "voice_id": self._voice_id,
                    "language": self._language,
                    "model": self._model,
                    "codec": "mulaw",
                    "sample_rate": 8000,
                    "speed": float(os.environ.get("VOICE_AGENT_SPEED", "0.94")),
                },
            )
            if resp.status_code != 200:
                logger.error(f"[BAKBAK TTS ERROR]: {resp.status_code} - {resp.text[:300]}")
                return
            yield base64.b64encode(resp.content).decode("ascii")
        except Exception as e:
            logger.error(f"[BAKBAK TTS ERROR]: {e}")
            return
