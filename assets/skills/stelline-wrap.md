---
name: stelline-wrap
description: Use for /stelline-wrap, wrapping an opted-in Stelline session or verifying a requested finish. Git operations require explicit authorization. For a checkpoint alone use Stelline Pause.
license: MIT
---

# Close a session safely

Read the [shared protocol](../../references/protocol.md) before acting. Use only the trusted Stelline kit. If unavailable, stop and ask for the kit.

Review the actual work and [finish requirements](../../references/continuity.md#optional-single-file-helper). Closing a session and declaring work finished are separate decisions. A wrap requests a checkpoint unless the user limits writes. Keep failed, pending or unknown checks open. If unfinished, save a pause with its blocker. Only record `--finish` for requested completion with current evidence, a named real check, verified resolution of any prior blocker and no remaining blocker. Select the evidence before review. Never invent a reviewer.

Decide what is authorized **before** planning Git actions. A plain wrap ends with the handoff. Leave the index, branch and remotes untouched. Neither a note, a passing check, nor the ability to isolate changes authorizes a commit. Do not offer a conditional commit as a step in an ordinary wrap.

Only for a current request that explicitly includes Git work: inspect the diff, branch, destination and existing staged work. Respect release rules. Preserve unrelated changes and exclude private memory. Stop on scope ambiguity or failing gates. Commit only authorized paths. A commit request grants no push authority. For an authorized push, avoid force and verify the remote commit.

Report the checkpoint state, remaining blocker, checks actually performed and whether Git was left untouched. Never publish a separate summary by default.
