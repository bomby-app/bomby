# Gemini 4 Live, without a thinking level

Status: superseded by [gemini-live-1.md](gemini-live-1.md), 2026-12-17. Accepted 2026-12-04; supersedes [gemini-3-8-live-not-extended-thinking.md](gemini-3-8-live-not-extended-thinking.md).

## Context

Google released Gemini 4 Live (`gemini-4-live`) on 2026-12-02. One endpoint replaces both `gemini-3.8-live` and `gemini-3.8-live-extended-thinking` at the same price: without a thinking level (or at `MINIMAL`) it behaves like 3.8 Live, with over 3x faster time to first audio; at `LOW`, `MEDIUM` or `HIGH` it reasons in the background and, like Extended Thinking, takes only `NON_BLOCKING` tools and no function response scheduling. Google reports 79.6% on Tau Voice v2, up from 65.1% on 3.8 Live, which is the multi-step tool use Bomby's handoff depends on ([notes](../gemini-notes.md)).

`livekit-plugins-google` 1.9.1 knows the model. Two fixes a thinking level needs are not released: no scheduling above `MINIMAL` (livekit/agents#8915, merged 2026-12-03) and not interrupting the model's own filler while `interaction_status` is `IN_PROGRESS` (livekit/agents#8926, open). Without the first, a silent tool output closes the session with 1007, as Extended Thinking did.

## Decision

`MODEL=fast` is `gemini-4-live` without a thinking level, the default for every call. `MODEL=thinking` is `gemini-4-live` at `THINKING_LEVEL`, for experiments only. `MODEL=3.8` keeps `gemini-3.8-live` for runs from source, to compare against while 4 is new. Extended Thinking is dropped.

## Consequences

- Revisit the thinking levels once a plugin release has #8915 and #8926; then they could be an option in Settings.
- The 30 prebuilt voices stay. Gemini 4 Live's library of over 2,000 and replicated voices are left out until there's a way to pick from that many.
- Drop `MODEL=3.8` once the owner's calls on 4 Live pass.
