# Gemini Live 1 with a thinking level

Status: accepted, 2026-12-17. Supersedes [gemini-4-live.md](gemini-4-live.md).

## Context

Google released Gemini Live 1 (`gemini-live-1`) on 2026-12-16 as the GA production upgrade from Gemini 4 Live, at the same token prices: better multi-step task completion (Tau-Bench 3.0 Voice 88.0%, up from 79.2%), more consistent voice, spoken progress updates while reasoning and calling tools, and 95% off cached input. It runs on `BidiGenerateContent`, so LiveKit's existing `RealtimeModel` path works with `livekit-plugins-google` 1.9.4 (livekit/agents#9247).

LiveKit's plugin warns that `gemini-live-1` calls tools only at `thinking_level` LOW, MEDIUM or HIGH; at unset or MINIMAL it answers without them. Bomby depends on `start_task` and the extension tools, so every call sends a level. Above MINIMAL the model reasons in the background and narrates progress while tools run, which suits Bomby's minutes-long tasks ([notes](../gemini-notes.md)).

## Decision

Gemini calls run on `gemini-live-1`. The thinking level is a Gemini option in Settings, a choice of `low`, `medium` or `high`, default `low`, sent as `thinking_config.thinking_level`. The `MODEL` and `THINKING_LEVEL` env settings are removed; console runs use the default. `gemini-4-live` is dropped from Bomby and remains available at Google with no announced shutdown date.

## Consequences

- Calls need a live test on Gemini Live 1: greeting, background task and its result spoken, steering, interrupting, Google Search, resumed call and a long call.
- The 30 prebuilt voices stay. Gemini Live 1's 2,000+ presets and replicated voices are left out until there's a way to pick from that many.
- Duplex 1 (`gemini-live-duplex-1`) is left out for now: it needs the Live Interactions API, is v1beta, English-optimized and not meant for minutes-long tools or always-on calls.
