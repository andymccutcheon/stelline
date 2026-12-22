# Security policy

## Report a vulnerability privately

Use [GitHub private vulnerability reporting](https://github.com/andymccutcheon/stelline/security/advisories/new) for unintended file changes, exposure of sensitive material, unsafe path handling or other security concerns. Keep reproduction details out of public issues and pull requests.

Include the affected commit, operating system, Python version, command sequence and expected versus observed behavior. Use a small, fictional project. Remove credentials, personal paths, real handoffs, recovery files and private logs. If the private form is unavailable, open an issue requesting a private contact channel without disclosing the vulnerability.

## Supported versions

During the preview, security fixes target the latest `main` branch. Earlier snapshots have no separate maintenance schedule.

## Safe use

- Run helpers from a trusted copy. Review instructions from unfamiliar projects before giving an assistant permission to act on them.
- A handoff, summary, diff or rehearsal folder can contain readable project data. Keep it on private storage outside public repositories. The content checks can miss secrets. Checksums detect accidental changes and provide no encryption or proof of authorship.
- Use a disposable copy to try Bridge. Back up local edits and untracked files independently, check outside references, stop other writers and inspect the exact plan before approving a change. Each file is written separately.
- If an operation fails, preserve the project, journal and recovery directory. Review [Bridge recovery](references/bridge.md#exit-or-recover) before attempting another write.

Automated writes assume cooperative writers on a local POSIX filesystem. Filesystem locks cannot protect against an uncooperative editor, a malicious local process or a power failure.
