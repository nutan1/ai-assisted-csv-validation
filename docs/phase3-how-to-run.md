# Phase 3: how to run the RTM drafting test

Phase 3 asks an AI model to draft a risk rating and test cases for each requirement in a sample URS, and to point out weaknesses in the URS. A person then reviews every item. Rules run first and are already measured (9 of 9, see `evaluation/phase3_rules_results.md`). The AI part only has results after you do the steps below.

## The three rules that protect the evidence (same as Phase 2)

1. **New chat for every run.** No files, no earlier messages. The chat where this project was built has seen the answer key.
2. **Do not change the prompt, the criteria or the key after seeing results.** Make a v2 and keep v1 results if you want to improve.
3. **Report every run, including misses.**

The URS is fictional, so pasting it is fine.

## Steps

**1. Commit the tooling first.** Before any model run, so the history shows the criteria came first:

```
git add .
git commit -m "Phase 3: URS, answer key, rule checks, RTM drafter and tests (before any model run)"
git push
```

**2. Check the tests.** `python -m unittest discover -s tests` should end with `OK`. The `ERROR:` lines it prints are expected.

**3. Copy the prompt.** Open `prompts/rtm_draft_prompt_v1.md` in Notepad, Ctrl+A, Ctrl+C. (To rebuild it: `python src/rtm_drafter.py build-prompt`. Its SHA-256 should start `771f3cb3d176`.)

**4. Run it in a new chat, three times.** Use the same model each time and note its name. Copy only the JSON object the model replies with. Save as `evaluation\responses\p3_run1.json`, then `p3_run2.json`, `p3_run3.json` (Save as type: All files, Encoding: UTF-8).

**5. Commit the raw responses before scoring.**

```
git add evaluation/responses
git commit -m "Phase 3: raw model responses (3 runs), unscored"
git push
```

**6. Score all three in ONE command** (scoring runs one at a time overwrites the results):

```
python src/rtm_drafter.py score --response evaluation/responses/p3_run1.json evaluation/responses/p3_run2.json evaluation/responses/p3_run3.json --model "MODEL NAME" --operator "Nutan Majge" --date 2026-12-25
```

Use the real date. If it prints `ERROR in p3_run1.json`, it names the formatting problem (a missing requirement, a bad risk label). Fix the file, not the model. Exit code 1 means criteria not met. That is a result, not a crash.

Open `evaluation/phase3_results.md`. It lists A2 to A5 per run, risk agreement across runs, and every AI flag the key does not name.

**7. Review. You decide every item.**

```
python src/record_review.py --queue evaluation/phase3_review_queue.csv --reviewer "Nutan Majge"
```

There are three kinds of item, each with its own allowed answers (the tool re-asks if you type something else):

| Item | What you decide | Answers |
|---|---|---|
| ISSUE | Is this URS weakness real? Source shows whether rules, AI or both found it | confirm, dismiss |
| RISK | The final risk rating for a requirement | High, Medium, Low |
| TESTS | The drafted test cases for a requirement | accept, edit, reject |

Use `--status` to see what is open, `s` to skip, `q` to quit and continue later. If the screen hangs in Git Bash, prefix with `winpty`. Take the time to read the requirement text shown with each RISK and TESTS item. Accepting everything quickly is the automation-bias risk (R6), and the report counts your accept, edit and reject choices.

**8. Build the reviewed RTM.**

```
python src/rtm_drafter.py report
```

It writes `evaluation/phase3_human_review_summary.md` and `reports/phase3_rtm_reviewed.csv`, and says if review is incomplete.

**9. Commit.**

```
git add .
git commit -m "Phase 3: scored results, human review and reviewed RTM"
git push
```

## What the tool never does

It never fills in a decision, never edits the AI columns, and never reads the answer key when building the prompt or the queue. Only `evaluate_urs_checks.py` and the `score` command read the key, to compare after the fact.
