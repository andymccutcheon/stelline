# OpenCode V2 working-memory adapter (experimental)

This optional plugin runs from a **trusted checkout** of Stelline. It uses the sibling kit's `stelline` launcher, never a script discovered inside the session project. It isn't installed by the skill installer. Test the checkout first:

```sh
node --test adapters/opencode/test.mjs
```

For a separately approved trial, add the absolute path to `adapters/opencode/index.mjs` to the [V2 plugin list](https://opencode.ai/docs/build/plugins). Use a disposable configuration and project. Do not load two Stelline compaction plugins together. Removing the entry disables the adapter. No handoff, shadow or provider settings are written.

The plugin resolves the session location on each hook, stops at repository and older ICM routes, respects prior summary results and uses the same read-only path for manual and automatic memory. The compaction hook runs one `compact preview --working --brief` with a 1,800-byte budget and a five-second helper timeout. Only a clean preview becomes a historical user-role supplement. On a hold it can supply an explicitly incomplete set of recorded protections, without progress or next-step claims. Logs contain neither project material nor paths. A session without a route gets no supplement.

If the full text is too large, the recovery instruction points to [whole-record pages](../../references/compaction.md#budgets-and-recovery) from the trusted kit. If evidence is stale or facts are unsealed, only a guard lookup is offered when available. A damaged source supplies no project prose. Replace `ROOT` with the verified session project. Follow every `next` and restart on a changed revision. The hook never fetches successive pages or clears the hold itself.

**Data exposure:** enrolled project text can be sent to the configured compaction provider, including during background preparation. Use only projects cleared for that provider. The primary context hook supplies a short, trusted recovery instruction on each routed turn, independent of the summary. It does not insert project prose into system instructions or force the assistant to comply.

The 2,000-byte envelope guard is conservative for OpenCode v2.4.3's text clipping, **not** a guarantee of available model context or delivery. A shortened request can drop an entire message; a background summary can become stale; provider-native checkpoints are opaque. The plugin cannot verify what reached the provider. Reopen current files on resume. These tests use simulated hook events and real local helpers, not live compaction.
