# letter-guard

A last check on LLM-written letters before they are printed or sent to a real person.

I run a pipeline where Claude writes personal letters that a small real estate team mails to homeowners every week. Most of the time the letters are good. But a language model asked for a letter does not always return a letter, and once a letter is printed and mailed you can't take it back.

One week a change to the workflow broke the letter-writer's instructions. The model did not fail loudly. It returned its own working notes: "verify against the county record before relying on it", "Things I can draft if you tell me which you want", `[Name, phone, email]`. The output looked fine to the pipeline, so it went to print.

`letter-guard` is the check I wrote after that. It sits between the model and the printer.

## What it catches

| Failure | Example |
|---|---|
| The model talking to the operator | "Here is a draft letter for the owner. Let me know if you would like a second version." |
| Research notes | "Observations: ... Cautions: verify against the county record ..." |
| Unfilled placeholders | `[Address]`, `[phone]`, `{{name}}`, `TBD`, `undefined` |
| Markdown / note formatting | `**Option 1**`, numbered option lists, `## headings` |
| A repeated greeting or sign-off | the template adds "Dear ..." and the signature, so the body must not |
| Empty, too short, too long | a blank response, a two-line stub, a five-page ramble |

You can add your own internal words (your CRM, data vendors, field names) with `extra_terms`.

## How it is used

Each letter is checked on its own. A failing letter is **not** printed and not silently dropped. It is swapped for a known-good standard letter, so that person still gets something correct. The operator gets one summary line.

If half or more of a batch fails, the problem is not the letters, it's the writer. The batch is flagged and printing stops until a person looks.

```python
from letter_guard import check_letter, check_batch

check_letter("Here is a draft letter for the owner ...")
# -> 'model talking to the operator'

result = check_batch(bodies, fallback=lambda i: standard_letter(recipients[i]))
print(result.summary())
# Letter check: 21/22 clean, 1 swapped for the standard letter
if result.writer_broken:
    stop_and_alert()
```

Command line, for a JSON list of letter bodies (exits 1 if any fail, so it can gate a print step):

```
python -m letter_guard examples/letters.json
```

## Results in production

- Replayed on the broken batch: **18 of 18** bad letters caught.
- Replayed on a normal batch the next week: **0 of 22** good letters flagged.
- One false alarm found and fixed early: "Here is a quick update..." is a normal sentence in a letter. Only "here is a draft/letter/version" counts as the model talking to the operator.

It runs inside an n8n workflow (the same rules in JavaScript) on every batch before the print packet is built, next to a human approval step in Telegram.

## Design notes

- **Rules, not another model.** A second LLM call could judge the letter too, but this check has to be cheap, deterministic and explainable: every failure has a one-word reason a non-technical person can act on.
- **Fail closed, but never leave someone without a letter.** The fallback letter keeps the mailing on schedule.
- **Batch-level alarm.** One bad letter is noise. Half a batch is a broken pipeline.
- **It is a floor, not a ceiling.** Patterns will not catch everything, so a person still reads a few letters from every batch before printing.

## Run the tests

```
python -m pytest -q
```

No dependencies beyond the Python 3.9+ standard library.

## License

MIT
