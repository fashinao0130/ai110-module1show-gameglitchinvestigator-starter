# AI Interactions Log

> **Stretch features only.** Only fill in the sections that apply to stretch features you attempted. If you did not attempt a stretch feature, leave its section blank or delete it. This file is not required for the core project.

---

## Agent Workflow (SF8)

> Document your experience using an AI agent (e.g., Cursor Agent, Claude, Copilot) to make multi-step changes autonomously.

**What task did you give the agent?**

My tests were failing, so I asked the AI to fix them. The problem was that `logic_utils.py` had placeholder functions that just errored out instead of real code, so I asked it to move the real, already-fixed game logic out of `app.py` and into `logic_utils.py`, and then help me get everything committed and pushed to GitHub.

**What did the agent do?**

- Ran `pytest` to show me exactly why the tests were failing (a `NotImplementedError`, because the real code was never moved over)
- Copied the four game-logic functions from `app.py` into `logic_utils.py`
- Changed `app.py` to import those functions instead of having the same code written twice
- Found a separate bug in the test file itself (it compared a tuple to a plain string, which could never match) and fixed that too
- Reran `pytest` to prove all 3 tests passed
- Helped me commit and push the changes, and later helped me fix a merge conflict when GitHub had a small change I didn't have on my computer yet

**What did you have to verify or fix manually?**

Before letting it change anything, I asked it to explain why it wanted to do the refactor so I actually understood it instead of just clicking yes. When it first rewrote `app.py`, it would have deleted the comments explaining each bug fix, so I caught that and asked it to keep them. I also checked the "3 passed" pytest output myself instead of just trusting it worked, and I made sure I understood each git step (like removing a token from the remote URL and revoking it) rather than letting it happen without knowing what it meant.

---

## Test Generation (SF7)

> Document how you used AI to help generate or improve tests.

| Edge Case | Prompt Used | AI-Suggested Test | Did It Pass? | Your Reasoning |
|-----------|-------------|-------------------|--------------|----------------|
| | | | | |
| | | | | |
| | | | | |

---

## Linting & Style (SF9)

> Document your use of AI for linting or code style improvements.

**Prompt used:**

```
<!-- Paste the prompt you gave the AI -->
```

**Linting output before:**

```
<!-- Paste relevant linter warnings/errors -->
```

**Changes applied:**

<!-- Describe what you changed based on the AI's suggestions -->

---

## Model Comparison (SF11)

> Compare two AI models on the same task.

**Task given to both models:**

<!-- Describe what you asked each model to do -->

| | Model A | Model B |
|-|---------|---------|
| **Model name** | | |
| **Response summary** | | |
| **More Pythonic?** | | |
| **Clearer explanation?** | | |

**Which did you prefer and why?**

<!-- Your conclusion -->
