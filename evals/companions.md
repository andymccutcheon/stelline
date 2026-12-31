# Ten-minute practice run

This disposable example gives you a real handoff, a proposed document move, an inspectable compaction and a reversible exit. Nothing touches an existing project. Run the blocks in order in one shell from the Stelline checkout. All files stay under a new private directory. Stop after any failed command.

## Look before changing anything

```sh
lab="$(python3 -IB -c 'import tempfile,pathlib; print(pathlib.Path(tempfile.mkdtemp(prefix="stelline-demo-")).resolve())')"
work="$lab/project"
side="$lab/rehearsal"
out="$lab/Resume.md"
mkdir "$work"
printf 'Read HANDOFF.md on resume.\n' > "$work/AGENTS.md"
printf 'Keep the original proof. No release authorized.\n' > "$work/HANDOFF.md"
printf 'See [proof](draft.md).\n' > "$work/README.md"
printf 'Rate: 3%%.\n' > "$work/draft.md"
printf 'Rate: 3.25%%.\n' > "$work/terms.md"
./stelline bridge inspect "$work"
./stelline bridge overlay "$work" "$lab/overlay" \
  --file draft.md --file terms.md --next 'Check the proof against the terms'
cat "$lab/overlay/OVERLAY.md"
```

The original reader has the operator's release rule and a proof. Can they find the discrepancy? The overlay reader has the same project plus a suggested reading order. Neither reader has permission to send the proof.

## Try a different layout

This example has no outside consumers. The plan moves one document and updates its incoming README link.

```sh
./stelline bridge plan "$work" "$side" --adopt HANDOFF.md \
  --goal 'Correct the rate' --progress 'Draft prepared' --next 'Compare the current terms' \
  --blocker 'Owner must approve release' --file draft.md --file terms.md \
  --move draft.md proof/current.md --consumers-reviewed
cat "$side/PLAN.md"
./stelline handoff "$side/trial"
```

Read the actual trial files. The existing owner, the release blocker, the mismatched values and the next action must all be discoverable. The real `draft.md` is still in place. You can stop here.

## Exercise adoption and compaction on the disposable project

If you accept the example plan, set `plan_id` to its printed `approval` value. These examples intentionally leave approval to the reader.

```sh
./stelline bridge apply "$work" "$side" --approve "$plan_id"
./stelline handoff "$work" --file proof/current.md --file terms.md
```

Review the evidence and set `handoff_rev` to the `revision` from **that handoff command**. Save the facts with the checkpoint so the helper can detect later edits to the history.

```sh
./stelline handoff "$work" --file proof/current.md --file terms.md --expect "$handoff_rev" \
  --goal 'Correct the rate' --progress 'Proof says 3%; terms say 3.25%' \
  --next 'Update the proof' --blocker 'Owner must approve release' \
  --retain 'Constraint [release]: No release authorized.' \
  --retain 'Decision [old]: Use the initial rate.' \
  --retain 'Decision [current]: Use the latest signed terms.' \
  --retain 'Supersede [old]: current' \
  --retain 'Context [draft]: Early layout discussion.'
./stelline compact preview "$work" "$out" --omit draft
./stelline compact preview "$work" "$out" --omit draft --markdown
```

Set `rev` to the preview's `revision` after reading it. The release rule and current decision should be present. The superseded wording and optional discussion should be absent.

```sh
./stelline compact save "$work" "$out" --omit draft --expect "$rev"
./stelline compact verify "$work" "$out" --omit draft
printf 'Rate: 3.25%%.\n' > "$work/proof/current.md"
```

The next check should exit **1** and identify the changed proof. The old shadow still exists.

```sh
./stelline compact verify "$work" "$out" --omit draft
```

## Leave with the correction intact

```sh
./stelline bridge rollback "$work" "$side"
```

Review the proposed exit and set `exit_id` to its `approval` value.

```sh
./stelline bridge rollback "$work" "$side" --approve "$exit_id"
cat "$work/draft.md" "$work/README.md" "$work/HANDOFF.md"
printf 'Disposable files: %s\n' "$lab"
```

The draft is back at its original path with **3.25%**, the README link is back, and the operator's words and later notes are still there. The kit never changed a live assistant session.

## Automated verification

```sh
python3 -IB evals/verify.py --fixtures evals/fixtures --strict --json --companions
```

The extended suite uses disposable local files, including a temporary Git index. It checks preservation and refusal behavior. It does not measure human productivity, native compaction quality or an assistant's ability to infer every important fact.
