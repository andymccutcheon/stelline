# Contributing to Stelline

A useful contribution starts with a project someone needs to resume. A confusing instruction, an unexpected refusal or a missing test is a good place to start.

## Report a problem

For a public [issue](https://github.com/andymccutcheon/stelline/issues), include your operating system, Python version, Stelline commit, the smallest example that reproduces the behavior, and what you expected. Replace real project content with invented names and text. If the problem involves unsafe writes, secret exposure or another security risk, use the [private reporting process](SECURITY.md).

## Test a change

Start from a fork, create a branch and run these commands from the repository root. Use macOS or Linux, Python 3.9 or newer and Git. The tests use the Python standard library and disposable projects.

```sh
python3 -IB evals/verify.py --fixtures evals/fixtures --strict --json
python3 -IB evals/verify.py --fixtures evals/fixtures --strict --json --companions
python3 -IB scripts/links.py .
```

The first command runs Core alone. The second includes Core, the optional companions and disposable skill installs. For an interactive example, follow the [disposable practice run](evals/companions.md). Keep testing away from live projects and installed skills.

## Send a pull request

- Describe the problem, how to reproduce it and the behavior your change introduces. Include the verification results.
- Exercise the public command or manual workflow. Add a regression for a bug and register required test names in [the strict runner](evals/verify.py).
- For writes, test refused approvals and preservation of existing work. For migrations, check reversal after later edits and recovery after interruption.
- Edit specialist instructions in [skills/](skills/README.md). The main skill reads them directly. The installer turns them into sibling skills with relative links back to the shared kit. Keep new runtime files in the installer’s allowlist.
- Preserve the standalone Core helper, existing ICM routes and human-readable files. Keep optional features independent.
- Update the [user guide](USER-GUIDE.md) or relevant operating reference when behavior changes. Use fictional examples. Leave handoffs, recovery copies, credentials and private logs out of the patch.

Contributions are distributed under the repository's [MIT license](LICENSE). Keep the original attribution with any reused material.
