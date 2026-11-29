# Model Card: Game Glitch Investigator Hint Coach

## Overview

**What it is:** a rule-based "agentic" hint coach inside a Streamlit number-guessing
game. After each wrong guess it plans (works out the range the secret can still be
in), acts (drafts a hint), checks (verifies the draft against the real secret), and
retries or falls back to a plain "higher/lower" hint if the draft is wrong.

**What it is not:** it is not a language model, it does not learn, and it makes no
network calls. Its behavior is fully determined by the guess history, so the same
history always produces the same hint.

**Intended use:** a low-stakes classroom game and a small demonstration of how to
verify and measure an automated helper. It is not intended for anything where a wrong
hint would cause real harm.

## 1. Limitations and Biases

- **It is narrow.** The coach only narrows a numeric range. It cannot explain its
  reasoning in natural language, adapt to a player's skill, or do anything outside
  this one game.
- **It assumes the secret is uniformly random.** Suggesting the midpoint is only the
  best move if every number in the range is equally likely. If the secret were chosen
  in a biased way, the coach would not notice and its suggestions would be less useful.
- **The check can only catch hints that are false.** A draft that is wrongly narrow
  but still happens to contain the secret passes the check. My stress test showed this
  directly: with 30% of drafts corrupted, no false hint reached the player, but
  precision ("tightness") fell from 100% to 82.5%.
- **"100% reliable" is a narrow claim.** The 100% soundness and consistency numbers
  apply to this game, these difficulty ranges, and the four scripted player strategies
  I simulated (random, edge-hugging, repeating, and following the coach). They do not
  say anything about real players or a different game.
- **The simulated players are not people.** I did no human evaluation, so I don't
  know whether real players find the hints clear, helpful, or confusing.
- **The oracle only works because the game is small.** I grade hints by brute force
  over every possible secret. That is not practical for a much larger problem.
- **Accessibility and language are untested.** Hints are English-only, and some
  messages rely on emoji. I did not test with a screen reader or other accessibility tools.
- **Hard mode is hard to win.** It allows 5 guesses for 1 to 100, but perfect binary
  search can need 7, so even a player who follows every hint wins only about 37% of the
  time. That is a difficulty choice I left alone, not a coach bug, but it does mean the
  game is less fair on Hard.
- **Narrow testing environment.** I ran everything on one machine (macOS, Python 3.13).
  Python 3.15 failed to install a dependency, so the README says to use 3.10 to 3.13.
- **Bias in the usual sense is minimal here.** The system uses no personal data and
  makes no decisions about people, so the usual concerns about unfair treatment of
  groups don't really apply. The biases that do exist are the design assumptions above.

## 2. Could the AI Be Misused, and How Would I Prevent It?

The realistic risks are small, but they are not zero.

- **Cheating.** "Developer mode" reveals the secret. It is off by default, but it is
  just a checkbox, so it is a convenience for testing, not a security control. If this
  game were ever used for scores or prizes, the secret would need to live only on the
  server, with the debug panel removed entirely.
- **Leaking the answer through logs.** I checked the logging code and ran a sample game:
  the log records guesses, outcomes, and the range of remaining possibilities, but never
  the secret itself. It appears only as the winning guess after someone has already won.
  I would keep that rule if I changed the logging.
- **False confidence in the method.** The bigger risk is someone seeing "100% sound"
  and assuming the technique makes any AI trustworthy. The numbers only cover this game.
  For a more consequential system, a check like this would need to be built and tested
  on that system's own failure modes, and a human would need to stay in the loop.
- **Abuse of the hint feature.** The coach only reads guess history and outputs a range,
  so there is nothing it can be tricked into saying beyond what the player already knows.
  Input is validated (blank, non-numeric, decimal, and out-of-range guesses are rejected),
  and the coach falls back to a plain hint instead of crashing.

I did not build rate limiting, authentication, or monitoring, because the app runs
locally with no accounts or network exposure. Those would be needed before hosting it publicly.

## 3. What Surprised Me While Testing Reliability

- **How much the tests depended on what graded the answer.** I expected the coach's own
  check to be enough, but it only became convincing when an independent brute-force
  oracle graded the hints separately. That also exposed the check's blind spot (hints
  that are wrongly narrow but still true) which the check could never have found itself.
- **The stress test result.** With 30% of drafts deliberately corrupted, the check step
  retried 16.7% of drafts and fell back on 1.6%, and zero false hints got through. I had
  expected more fallbacks, but a single retry fixes most bad drafts.
- **Hard mode.** Following every hint perfectly still wins only about 37% of Hard games.
  Testing the coach ended up revealing a game-balance question I hadn't been looking for.
- **Small engineering details broke reproducibility.** My "deterministic" faulty drafter
  was not reproducible, because Python randomizes string hashes on every run. The first
  simulation also wrote about 85,000 lines to the log and buried real gameplay. Neither
  was a logic bug, but both would have undermined trust in the results.
- **A test of mine was wrong, not the app.** One end-to-end test failed because I used a
  guess outside the allowed range, and the app was correct to reject it.

## 4. Collaboration with AI

I worked with Claude Code in my editor, one step at a time. It wrote most of the code,
tests, and documentation, and I directed the scope, made the decisions, and reviewed
the results. The AI suggested the overall design (an agentic plan, act, check hint coach
plus a reliability harness), and I approved it before any code was written.

**One suggestion I accepted: the plan, act, check design where the coach never sees the
secret.** The AI proposed that the coach should plan and draft hints only from the guess
history, and that the real secret should be used in just one place, the check step. I
accepted it because it made the check meaningful: the check was judging the draft against
information the drafter never had. It also became testable, since there is a test that
confirms the planning and drafting functions don't take the secret as an input. It made
the project easier to explain and to trust.

**One suggestion I did not accept as written: using the Claude API for the hints.** The
AI's first recommendation was to call the Claude API when a key was set, with an offline
rule-based fallback. I pushed back because I was worried about handling API keys safely
and about accidentally running up a bill, since I don't have much experience with either.
I asked whether I could do it without an API, and we changed course to a fully
rule-based coach with no keys, no network, and no cost. The AI had also floated an
optional local model, which I didn't take either. The trade-off is that the coach is less
"AI-like" than a language model would be, but it runs for free, anyone can reproduce it,
and the tests give the same results every time. I decided that was the better fit for
this project, and I say plainly above that the coach is rule-based.

**A second time I redirected it: scope in the README.** I asked for just a short summary
at the top of the README, and the AI kept all of the extra sections it had written
earlier. I told it we were going too fast and to wait for the full criteria before
rewriting anything, which is how the README ended up organized around the actual
requirements.

**Where the AI was wrong, and how it was caught.** While building, the AI made mistakes
that the test runs exposed: a test that used an out-of-range guess, a "deterministic"
test helper that wasn't, a logger that flooded the log file, and one sentence in the
report that described a limitation inaccurately. Running the tests and reading the real
output caught these, which is a good reminder that AI-written code and AI-written
claims both need to be checked.
