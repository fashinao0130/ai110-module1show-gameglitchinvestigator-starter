# 🎮 Game Glitch Investigator: The Impossible Guesser

## 🚨 The Situation

You asked an AI to build a simple "Number Guessing Game" using Streamlit.
It wrote the code, ran away, and now the game is unplayable. 

- You can't win.
- The hints lie to you.
- The secret number seems to have commitment issues.

## 🛠️ Setup

1. Install dependencies: `pip install -r requirements.txt`
2. Run the broken app: `python -m streamlit run app.py`

## 🕵️‍♂️ Your Mission

1. **Play the game.** Open the "Developer Debug Info" tab in the app to see the secret number. Try to win.
2. **Find the State Bug.** Why does the secret number change every time you click "Submit"? Ask ChatGPT: *"How do I keep a variable from resetting in Streamlit when I click a button?"*
3. **Fix the Logic.** The hints ("Higher/Lower") are wrong. Fix them.
4. **Refactor & Test.** - Move the logic into `logic_utils.py`.
   - Run `pytest` in your terminal.
   - Keep fixing until all tests pass!

## 📝 Document Your Experience

- [x] Describe the game's purpose.
- [x] Detail which bugs you found.
- [x] Explain what fixes you applied.

This is a Streamlit number-guessing game: pick a difficulty, the app picks a secret number in that difficulty's range, and you guess until you either get it or run out of attempts, getting a "too high"/"too low" hint after each try.

The app had several bugs when I started: the Normal and Hard difficulty ranges were swapped which means the Hard level  was actually easier, the hint text pointed the wrong direction (ex: "Too High" guess told you to go higher instead of lower), guesses were compared as strings instead of numbers on every other attempt potentially causing wrong hints, "New Game" didn't fully reset the game state, and the debug panel showed the previous click's state instead of the current one because of the order things were drawn in.

I fixed the swapped ranges, corrected the hint direction to match the outcome, removed the string-comparison bug so guesses always compare as numbers, made "New Game" reset every piece of state, and reordered the code so the guess is processed before anything is displayed, so the screen always reflects the current state.

## 📸 Demo Walkthrough

Describe your fixed game in numbered steps so a reader can follow along without watching a video:

1. Open the app and choose a difficulty (Easy, Normal, or Hard) from the sidebar. The allowed number range and attempt count update to match.

2. Type a guess into the input box and click "Submit Guess".A hint appears telling you to go higher or lower, matching the actual direction of the secret number.

3. The "Attempts left" count in the banner goes down each try, and each past guess appears in the "Developer Debug Info" panel, numbered starting from 1.

4. When you guess the secret number correctly balloons appear and displays a "You won" message which shows your final score, and further guesses are blocked until you start a new game.

5. Click "New Game " and the secret number, score, attempts, and status all reset, and a "New game started" message confirms it.

**Screenshot** *(optional)*: <!-- Insert a screenshot of your fixed, winning game here -->

## 🧪 Test Results

```
pytest tests/ -v

tests/test_game_logic.py::test_winning_guess PASSED                      [ 33%]
tests/test_game_logic.py::test_guess_too_high PASSED                     [ 66%]
tests/test_game_logic.py::test_guess_too_low PASSED                      [100%]

============================== 3 passed in 0.02s ===============================
```

## 🚀 Stretch Features

- [ ] Not attempted for this submission.
