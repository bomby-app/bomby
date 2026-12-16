"""Gemini Live, with the user's Google AI Studio key ([notes](../../docs/gemini-notes.md)).

Calls run on Gemini Live 1 (`gemini-live-1`). Its thinking level is a provider option,
`low` by default: Gemini Live 1 calls tools only at `low`, `medium` or `high`, and above
`minimal` it reasons in the background and narrates progress while tools run.
"""

from collections.abc import Mapping
from typing import ClassVar, override

from google.genai import types
from livekit.agents import llm
from livekit.plugins import google
from livekit.plugins.google.tools import GoogleSearch

from .provider import Choice, Option, OptionValue, Switch, Tools, Voice, VoiceProvider

MODEL = "gemini-live-1"
THINKING_LEVEL = "thinking_level"
THINKING_LEVELS = ("low", "medium", "high")
DEFAULT_THINKING_LEVEL = "low"


# The language the user speaks. Gemini's native-audio models pick their spoken language
# themselves (no language code), so the prompt holds them to it; the transcription takes a
# hint, which stops noise being written down as Portuguese or Russian (2026-11-04).
LANGUAGE_CODES = ["en-US"]

# Gemini's 30 prebuilt voices: name, style and pitch, as Google lists them for Gemini 3.8
# (ai.google.dev/gemini-api/docs/speech-generation#voices, and AI Studio for the pitch,
# 2026-11-04). Gemini Live 1 supports all of them. Its larger library (over 2,000, `GET
# /v1beta/voices?type=prebuilt`) and custom voices are left out for now.
PREBUILT_VOICES = (
    ("Zephyr", "Bright", "Higher"),
    ("Puck", "Upbeat", "Middle"),
    ("Charon", "Informative", "Lower"),
    ("Kore", "Firm", "Middle"),
    ("Fenrir", "Excitable", "Lower middle"),
    ("Leda", "Youthful", "Higher"),
    ("Orus", "Firm", "Lower middle"),
    ("Aoede", "Breezy", "Middle"),
    ("Callirrhoe", "Easy-going", "Middle"),
    ("Autonoe", "Bright", "Middle"),
    ("Enceladus", "Breathy", "Lower"),
    ("Iapetus", "Clear", "Lower middle"),
    ("Umbriel", "Easy-going", "Lower middle"),
    ("Algieba", "Smooth", "Lower"),
    ("Despina", "Smooth", "Middle"),
    ("Erinome", "Clear", "Middle"),
    ("Algenib", "Gravelly", "Lower"),
    ("Rasalgethi", "Informative", "Middle"),
    ("Laomedeia", "Upbeat", "Higher"),
    ("Achernar", "Soft", "Higher"),
    ("Alnilam", "Firm", "Lower middle"),
    ("Schedar", "Even", "Lower middle"),
    ("Gacrux", "Mature", "Middle"),
    ("Pulcherrima", "Forward", "Middle"),
    ("Achird", "Friendly", "Lower middle"),
    ("Zubenelgenubi", "Casual", "Lower middle"),
    ("Vindemiatrix", "Gentle", "Middle"),
    ("Sadachbia", "Lively", "Lower"),
    ("Sadaltager", "Knowledgeable", "Middle"),
    ("Sulafat", "Warm", "Middle"),
)

# Gemini's own Google Search: it runs on Google's side, so the prompt needn't mention it
# and there's nothing for Bomby to answer (owner, 2026-11-06).
GOOGLE_SEARCH = "google_search"


class Gemini(VoiceProvider):
    id: ClassVar[str] = "gemini"
    name: ClassVar[str] = "Gemini"
    key_env: ClassVar[str] = "GOOGLE_API_KEY"
    # A voice's id is its name, the way the plugin takes it.
    voices: ClassVar[tuple[Voice, ...]] = tuple(
        Voice(name, name, f"{style}, {pitch.lower()} pitch")
        for name, style, pitch in PREBUILT_VOICES
    )
    default_voice: ClassVar[str] = "Leda"
    voice_env: ClassVar[str] = "GEMINI_VOICE"
    options: ClassVar[tuple[Option, ...]] = (
        Switch(GOOGLE_SEARCH, default=True),
        Choice(
            THINKING_LEVEL,
            values=THINKING_LEVELS,
            default=DEFAULT_THINKING_LEVEL,
        ),
    )

    @property
    @override
    def model(self) -> str:
        return MODEL

    @override
    def realtime_model(
        self, voice: str, options: Mapping[str, OptionValue], backend: str
    ) -> llm.RealtimeModel:
        # Everything Gemini gets at connect time is final for the session: Bomby changes no
        # instructions or tools mid-call.
        level = str(options.get(THINKING_LEVEL, DEFAULT_THINKING_LEVEL))
        return google.realtime.RealtimeModel(
            model=MODEL,
            voice=voice,
            input_audio_transcription=types.AudioTranscriptionConfig(
                language_codes=LANGUAGE_CODES
            ),
            output_audio_transcription=types.AudioTranscriptionConfig(),
            thinking_config=types.ThinkingConfig(
                thinking_level=types.ThinkingLevel(level.upper())
            ),
        )

    @override
    def tools(self, options: Mapping[str, OptionValue]) -> Tools:
        return [GoogleSearch()] if options.get(GOOGLE_SEARCH) else []


GEMINI = Gemini()
