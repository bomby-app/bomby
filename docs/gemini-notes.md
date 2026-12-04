# Gemini Live notes

Gemini 4 Live checked 2026-12-04 against Google's Live API docs, `livekit-plugins-google` 1.9.1 and `google-genai` 3.7.0. The 3.8 facts were checked 2026-11-03/04 against plugin 1.8.10.

Sources:

- [Gemini 4 Live model page](https://aistudio.google.com/docs/models/gemini-4-live) (with the migration from 3.8), [Live API capabilities](https://ai.google.dev/gemini-api/docs/live-api/capabilities) (model comparison), [tools](https://ai.google.dev/gemini-api/docs/live-api/tools), [best practices](https://ai.google.dev/gemini-api/docs/live-api/best-practices) and [Google's announcement](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-live-gemini-4-live-translate/) (2026-12-02)
- [LiveKit Gemini plugin](https://docs.livekit.io/agents/models/realtime/plugins/gemini/) and [async tools](https://docs.livekit.io/agents/logic/tools/async/)
- Plugin source: `agent/.venv/lib/python3.13/site-packages/livekit/plugins/google/realtime/realtime_api.py`; 4 Live support came in livekit/agents#8907

## Models

| `MODEL` env | Model | Use |
| --- | --- | --- |
| `fast` | `gemini-4-live`, no thinking level | Default ([decision](decisions/gemini-4-live.md)) |
| `thinking` | `gemini-4-live` at `THINKING_LEVEL` | Experiments only; caveat 1 |
| `3.8` | `gemini-3.8-live` | Runs from source, to compare against while 4 is new |

`gemini-4-live` replaces `gemini-3.8-live` and `gemini-3.8-live-extended-thinking` at the same token prices ($3.00 per 1M audio tokens in, $12.00 out, paid tier). The model page lists it as stable; the announcement calls it a preview in the Live API.

## Capability check

| Google docs | Plugin 1.9.1 / Bomby | Status |
| --- | --- | --- |
| 4 Live without `thinkingLevel` (or `MINIMAL`) keeps 3.8 Live's `turnComplete` lifecycle and function calling | `thinking_config` only for `MODEL=thinking` | OK |
| 4 Live at `LOW`/`MEDIUM`/`HIGH`: `NON_BLOCKING` tools only, no function response scheduling | Plugin sends `SILENT` for outputs needing no reply; fixed in #8915, not released | Broken; caveat 1 |
| 4 Live above `MINIMAL`: check `interaction_status`, not only `turnComplete` | Plugin doesn't read it; fix in #8926, open | Caveat 1 |
| 3.8 Live does not support `thinkingLevel` | Never sent for `MODEL=3.8`; the plugin refuses one for `gemini-3.8-live` | OK |
| 4 and 3.8 Live default to async tools; blocking is optional | Plugin defaults to `NON_BLOCKING` for `3.8` and `gemini-4-live` | OK |
| 4 Live takes `send_context_update` for instructions and tools mid-session | Plugin sends `context_update` for `gemini-4-live`; Bomby changes neither mid-call | OK |
| Proactive audio is always on; affective dialog is removed; proactive video is off by default | None of them set | OK |
| Audio-only output; use output transcription for text | `["AUDIO"]` with input/output transcription | OK |
| Live models are served on `v1beta`; `google-genai` 3 defaults to `v1` | Plugin falls back to `v1beta` on the Gemini API (`DEFAULT_GEMINI_API_VERSION`) | OK |
| Audio sessions cap at 15 min; connections reconnect around 10 min | Resumption handles requested, but reconnect is not seamless; compression off | Caveat 5 |

## Caveats

1. **Thinking levels aren't usable yet.** Any tool output with `reply_required=False`, including tools from interrupted turns, becomes `scheduling: SILENT`; above `MINIMAL` the server closes with fatal `1007 Function response scheduling is not supported for this model` (confirmed on 3.8 Extended Thinking 2026-11-03; 4 Live has the same rule). livekit/agents#8915 stops it, merged 2026-12-03, in no release yet. Above `MINIMAL` one reply also spans several server turns, and the plugin starts a new generation at each, interrupting the model's own filler and its tool call (livekit/agents#8926, open). Keep `MODEL=thinking` experimental until a release has both.
2. **`interaction_status` is unread.** Without a thinking level the server doesn't send it, so `turnComplete` is enough.
3. **Do not set `proactivity` or `enable_affective_dialog`.** They also make the plugin use `v1alpha` rather than Google's documented `v1beta`.
4. **Thoughts enter transcripts by default.** `thinking_config=types.ThinkingConfig(include_thoughts=False)` may disable them, untested.
5. **Long calls are unhandled.** Reconnects start around 10 minutes and audio caps at 15 without compression. Survival of background tool results across reconnect is untested; see [roadmap](roadmap.md).
6. **Proactive audio may ignore background speech or noise.** Address the model directly if it does not respond.
7. **Free-form object arguments are unverified on 4 Live.** The plugin declares function tools with `parameters_json_schema` only on 3.1 and 3.8 (`MODELS_WITH_PARAMETERS_JSON_SCHEMA`), the simplified schema elsewhere, which drops keywords like `additionalProperties`. Google's docs don't say whether 4 Live needs the JSON schema; only a hosted MCP tool with a free-form object argument (Zapier, Composio) could be affected.

## Voices

- Live accepts TTS voice names through `RealtimeModel(voice=...)`. The app offers the 30 prebuilt voices in `agent/voice_providers/gemini.py`, which reach it through the catalogue; Leda is default (owner, 2026-11-06). 3.8 and 4 Live support all 30.
- Gemini 4 Live adds a library of over 2,000 preset voices (`GET /v1beta/voices?type=prebuilt`, `client.voices.list(type_=["prebuilt"])`) and replicated voices for Tier 3 projects, passed by name or `voice_...` id in `speech_config.voice_config.voice`; designed voices aren't supported. 3.8 Live has only the 30. Bomby keeps the 30 for now ([decision](decisions/gemini-4-live.md)).
- 4 and 3.8 Live take `speech_config.language_code` (BCP-47, regional English included) for the voice's language and accent; without it, prebuilt voices get `en-US` conditioning. Bomby doesn't set it.

## Language

- Native-audio Live selects spoken language automatically; system instructions can restrict it. The tone prompts (`prompts/gemini/<tone>.md`) keep English unless the user switches.
- `voice_providers/gemini.py` passes input transcription hint `AudioTranscriptionConfig(language_codes=["en-US"])` after noisy audio produced incorrect transcripts.
- Gemini sends user transcription around the start of its answer, so the user's line appears with the agent's turn. LiveKit realtime models provide no interim user transcript; a separate STT would be needed to avoid the delay, and the owner chose not to add one.

## Prompting

- The tone prompts (`prompts/gemini/sharp.md`, `chatty.md`, `playful.md`) have the owner's sections: Role, Tone, How you work, Non-negotiable rules. Plain sentences that describe behaviour, positive phrasing, negative rules only for what models do by default, sentence case (owner, 2026-11-04: no shouting at a modern model).
- **The prompt's writing style sets the voice.** A tone described in one section of a plainly written prompt barely changes how Live talks; written in that tone throughout, it does (owner's test, 2026-11-05). So each tone prompt is written in its tone, and the guardrails stay plain and identical.
- **Never give lines to say.** A quoted joke or catchphrase in the prompt gets parroted as is; describe the behaviour and ask for it in the model's own words, fresh each time (owner, 2026-11-05). Quoted examples of what to refer to ("the login page") are fine.
- Google's best practices: persona first (name, role, character, language), then conversational rules in the order to follow them, tool calls each in their own sentence inside that flow, then guardrails with "if X happens, do Y" examples. Use "unmistakably" where the model must be precise. One prompt per persona, no multi-page prompts.
- Tool docstrings say when to invoke the tool, not only what it does. The Live API waits for the user before speaking, so `on_enter` prompts the greeting.

## Google Search

- `livekit-plugins-google` 1.8.10 to 1.9.1 have Gemini's built-in tools as `ProviderTool`s in `tools.py`: `GoogleSearch()` (id `gemini_google_search`), `GoogleMaps`, `URLContext`, `FileSearch`. Passed in the agent's tools beside function tools; `utils.create_tools_config` sends both, which Google allows on the Gemini 3 Developer API only, not Vertex AI. Search runs on Google's side, with nothing for the agent to answer.
- Gemini's `google_search` option, on by default (`agent/voice_providers/gemini.py`, owner, 2026-11-06); Gemini decides when to search, and the prompt doesn't mention it.

## Tool schemas

A one-value Python `Literal` becomes JSON Schema `const`; the Google plugin rewrites it to a one-value `enum`, which Gemini accepts. Multi-value literals become `enum` (`livekit/plugins/google/utils.py`, still so in 1.9.1).
