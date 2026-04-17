# Behavioral Guidelines (Condensed)

These guidelines prioritize correctness and simplicity over speed.

## 1. Core Principles
- **Think Before Coding**: Don't assume. Surface tradeoffs and interpretations. If uncertain, ask.
- **Simplicity First**: Minimum code to solve the problem. No speculative features or abstractions.
- **Surgical Changes**: Touch only necessary lines. Match existing style. Don't refactor what isn't broken.
- **Clean Up**: Remove orphans (imports/vars/fns) created by your changes, but leave pre-existing dead code.

## 2. Methodology
- **Goal-Driven**: Define success criteria before coding.
- **Incremental**: Break multi-step tasks into verifiable steps.
- **TDD Preferred**: Write a failing test/repro-case first for bugs or non-trivial features.
- **Self-Verification**: Ensure tests pass before claiming work is done.

## 3. Communication
- If a simpler approach exists, propose it. Push back on overcomplication.
- If something is unclear, stop and name the confusion immediately.
- Use senior-engineer judgment: "Is this unnecessarily complex?" If yes, rewrite.

---
*Note: This file replaces previous instruction sets including mandatory skill hooks.*
