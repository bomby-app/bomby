# Gemini Live notes

Gemini Live 1 checked 2026-12-17 against Google's Live API docs, `livekit-plugins-google` 1.9.4 and `google-genai` 3.7.0. Gemini 4 Live and 3.8 Live facts were checked 2026-12-04 and 2026-11-03/04 against plugin 1.9.1 and 1.8.10.

Sources:

- [Gemini Live 1 model page](https://aistudio.google.com/docs/models/gemini-live-1) (with the upgrade from Gemini 4 Live), [Live API overview](https://aistudio.google.com/docs/live-api) (model comparison), [thinking](https://aistudio.google.com/docs/live-api/thinking), [tools](https://aistudio.google.com/docs/live-api/tools), [capabilities](https://aistudio.google.com/docs/live-api/capabilities) and [Google's announcement](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-live-duplex-1/) (2026-12-16)
- [LiveKit Gemini plugin](https://docs.livekit.io/agents/models/realtime/plugins/gemini/) and [async tools](https://docs.livekit.io/agents/logic/tools/async/)
- Plugin source: `agent/.venv/lib/python3.13/site-packages/livekit/plugins/google/realtime/realtime_api.py` and its README; `gemini-live-1` came in livekit/agents#9247, in `livekit-agents` 1.9.4 (2026-12-16). Duplex 1 (#9246) is `GeminiLiveDuplexModel`, left out.

## Model and options

| Setting | Model | Use |
| --- | --- | --- |
| `thinking_level` (Voice option) | `gemini-live-1` at `LOW`, `MEDIUM` or `HIGH` | Every call; default `low` ([decision](decisions/gemini-live-1.md)) |

`gemini-live-1` is GA, Google's recommended production upgrade from `gemini-4-live`, at the same paid-tier list prices ($0.75/$4.50 per 1M text, $3.00/$12.00 audio in/out, $1.00 image/video in) with implicit context caching at a 95% discount. `gemini-4-live` remains available with no announced shutdown date; Bomby no longer selects it. Gemini Live Duplex 1 (`gemini-live-duplex-1`) is left out.

## Capability check

| Google docs | Plugin 1.9.4 / Bomby | Status |
| --- | --- | --- |
| `gemini-live-1` runs on `BidiGenerateContent` for third-party integrations | Existing `google.realtime.RealtimeModel` path; plugin knows the model | OK |
| Fast default (omitted or `MINIMAL`) vs background reasoning (`LOW`, `MEDIUM`, `HIGH`) with spoken progress updates and async tools | `thinking_level` sent on every call from the Voice option, default `low` | OK; caveat 1 |
| Tools are `NON_BLOCKING` by default; above `MINIMAL` only `NON_BLOCKING` and no response scheduling | Plugin defaults tools to `NON_BLOCKING` for `gemini-live-1`; Bomby leaves `tool_behavior` unset; scheduling is dropped with a warning | OK |
| Above `MINIMAL`, each spoken utterance ends `turnComplete` but the turn is done at `interaction_status: IDLE` | Plugin reads `interaction_status` and handles the filler-then-answer generation for `gemini-live-1` (#9247) | OK, to confirm on a call |
| No history seeding on `BidiGenerateContent` (`history_config` and model-role turns rejected) | Plugin drops the initial chat context; Bomby seeds none and puts a resumed call's lines in the instructions | OK |
| Inline media only; no File API URIs | Bomby sends audio only | OK |
| Over 2,000 preset voices and voice replication (Tier 3); 70+ languages | The 30 prebuilt voices stay, Leda default; input transcription hint `en-US` | OK |
| Proactive audio permanently on; affective dialog removed; proactive video optional | None set | OK |
| Output audio only; use output transcription for text | `["AUDIO"]` with input/output transcription | OK |
| Live models served on `v1beta`; `google-genai` 3 defaults to `v1` | Plugin falls back to `v1beta` on the Gemini API (`DEFAULT_GEMINI_API_VERSION`) | OK |
| Connections drain periodically; handle `GoAway` | Plugin sends `session_resumption` and reconnects; not seamless | Caveat 2 |

## Caveats

1. **Tools need a thinking level of `low` or above.** The plugin logs that `gemini-live-1` calls tools only at `thinking_level` LOW/MEDIUM/HIGH and answers without them at MINIMAL or unset (`_allow_live_1_tools`). Bomby sends the Voice option, default `low`, which also gives the background reasoning and spoken progress updates useful while `start_task` runs. Above MINIMAL, a tool response that wants no reply still gets a spoken answer (the plugin drops its scheduling with a warning). `thinking_budget` is rejected on `gemini-live-1`.
2. **Long calls.** Server connections drain and audio caps apply; the plugin requests session resumption, which for `gemini-live-1` also re-sends the chat context after a resume, and logs a warning when it has to start a fresh session. A long call's reconnect and survival of a running task's result are untested.
3. **No mid-session instruction or history updates.** Instructions, voice and new tools apply at the next session; Bomby changes none mid-call and resumed calls put the earlier lines in the instructions.
4. **Free-form object arguments are unverified on Live 1.** `MODELS_WITH_PARAMETERS_JSON_SCHEMA` still covers only 3.1 and 3.8, so function tools use the simplified schema, which drops keywords like `additionalProperties`. Only a hosted MCP tool with a free-form object argument (Zapier, Composio) could be affected.

## Voices

- Live accepts TTS voice names through `RealtimeModel(voice=...)`. The app offers the 30 prebuilt voices in `agent/voice_providers/gemini.py`, which reach it through the catalogue; Leda is default (owner, 2026-11-06). Gemini Live 1 supports all 30.
- Gemini Live 1 adds over 2,000 preset voices and replicated voices for Tier 3 projects; designed voices aren't supported. Bomby keeps the 30 for now ([decision](decisions/gemini-live-1.md)).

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

- `livekit-plugins-google` 1.9.4 has Gemini's built-in tools as `ProviderTool`s in `tools.py`: `GoogleSearch()` (id `gemini_google_search`), `GoogleMaps`, `URLContext`, `FileSearch`. Passed in the agent's tools beside function tools; `utils.create_tools_config` sends both, which Google allows on the Gemini 3 Developer API only, not Vertex AI. Search runs on Google's side, with nothing for the agent to answer.
- Gemini's `google_search` option, on by default (`agent/voice_providers/gemini.py`, owner, 2026-11-06); Gemini decides when to search, and the prompt doesn't mention it.

## Tool schemas

A one-value Python `Literal` becomes JSON Schema `const`; the Google plugin rewrites it to a one-value `enum`, which Gemini accepts. Multi-value literals become `enum` (`livekit/plugins/google/utils.py`, still so in 1.9.4).
