# Phase 2: how to run the GxP classifier test

The tool builds a prompt, you paste it into an AI chat, save the answer, and the tool scores it against the answer key. No account setup, no API key, no network access from the scripts. You are the operator and also the human reviewer.

## Before you start: three rules that protect the evidence

1. **Use a new chat each time.** Open a brand-new conversation with no files and no earlier messages. The chat where this project was built has seen the answer key, so it cannot be used as a fair test.
2. **Do not change the prompt after seeing results.** If you improve it, save it as a new version (v2) and keep the v1 results. Re-running until the result looks good, and reporting only that run, would be cherry-picking.
3. **Report every run, including bad ones.** A miss is a finding, not a failure of the project. The review queue exists because misses happen.

The data is fictional, so pasting it into a chat is fine. Never paste real company content.

## Steps

**1. Get the prompt.** It is already in the repo at `prompts/gxp_classification_prompt_v1.md`. To rebuild it:

```
python src/gxp_classifier.py build
```

(Use `python3` on Mac or Linux.) The tool prints a SHA-256 fingerprint. The results report records it, so anyone can confirm which prompt was used.

**2. Copy the prompt.** Open the file in Notepad, select all (Ctrl+A), copy (Ctrl+C).

**3. Run it in a new chat.** Paste into a new conversation and send. Note the **model name** shown in the model selector. You will need it in step 6.

**4. Save the answer.** The model replies with a JSON list. Copy only that list. Open Notepad, paste, then **File, Save As**:
- Folder: `evaluation\responses`
- File name: `run1.json`
- Save as type: **All files**
- Encoding: **UTF-8**

**5. Repeat twice more** in two more new chats, saving `run2.json` and `run3.json`. Three runs show whether the model gives the same answer each time (risk R5).

**6. Score the runs.** In Git Bash, from the project folder:

```
python src/gxp_classifier.py score --response evaluation/responses/run1.json evaluation/responses/run2.json evaluation/responses/run3.json --model "MODEL NAME AS SHOWN IN THE CHAT APP" --operator "Your Name" --date 2026-12-25
```

Use the real date you ran it. If the tool prints `ERROR in run1.json`, it names the problem, for example a missing library or a confidence above 1. Fix the file and run again. That is a formatting problem, not a re-run of the model.

**7. Read the results.** Open `evaluation/phase2_results.md`. The command also prints one line per run ending in `criteria MET` or `criteria NOT MET`. The tool exits with code 1 when criteria are not met. That is not a crash.

**8. Act as reviewer.** You make every decision. No Excel is needed. In Git Bash, from the project folder:

```
python src/record_review.py --reviewer "Your Name"
```

For each item it shows what the AI proposed and why a person must look. Type your decision, then your comment, and it saves straight away. Type `s` to skip an item or `q` to quit and carry on later. It never fills in a decision for you, never changes the AI columns, and will not overwrite an earlier decision. To change one on purpose:

```
python src/record_review.py --reviewer "Your Name" --amend "S03/Supplier Contacts"
```

The earlier decision stays visible inside the new comment. To see what is still open:

```
python src/record_review.py --status
```

If the screen shows no prompt, or the tool seems to hang in Git Bash, run it as `winpty python src/record_review.py --reviewer "Your Name"`. Avoid commas in a comment only if you edit the CSV by hand. The tool handles them correctly.

This file, with the AI's output and your decision side by side, is the start of the audit trail for Phase 4.

**9. Commit.**

```
git add .
git commit -m "Phase 2: first classifier runs and review queue"
git push
```

## What the criteria mean

Set before any run, in `docs/intended-use-and-risk-assessment.md`:

| Criterion | Why |
|---|---|
| No GxP library called non-GxP | The costly error. It removes regulated records from validation scope. |
| Every library correct | "Unsure" is safe but counts as not correct, since a person must then decide. |
| The mixed site is flagged for a person | The tool must not resolve an ambiguous site on its own. |

## What to say in an interview

- The model proposes, rules roll up and queue, and a person decides.
- The prompt, model name and every response are recorded, so a result can be reproduced and checked.
- The task is easy on purpose at this stage. File names give the answer away. The honest conclusion from a good score is "the pipeline works", not "AI classifies GxP reliably".
- Confidence numbers are the model's own statement. They are a reason to look, not a probability.
