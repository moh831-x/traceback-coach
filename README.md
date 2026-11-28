# Traceback Coach

A standalone Python debugging workbench built during the November 23–December 2, 2026 Muse Ember Hackathon. Paste a traceback and, optionally, the few lines around the error. Review the exact data first. Muse Ember returns a likely cause, evidence, one diagnostic test, and how to interpret its result. It never executes or edits pasted code.

[Watch the three-minute demo](https://github.com/moh831-x/traceback-coach/releases/download/hackathon-resubmission/traceback-coach-demo.mp4) · [Narration transcript](docs/demo-narration.txt)

![Traceback Coach local workbench](docs/workbench.png)

## Try it offline

Requires Python 3.11+; no package install. From this folder:

```sh
python3 coach.py
```

Open <http://127.0.0.1:8765>. Choose a built-in example and click **Show offline card**. These cards are saved examples, not AI output. You can also preview the redaction for a custom traceback without contacting Meta.

## Try Muse Ember

Create a project API key in <https://dev.meta.ai/> and check your credit in Billing. Don't paste the key into the coach, a chat, or source code. Stop the offline server (Control-C) and start:

```sh
python3 coach.py --live
```

The terminal asks for the key with hidden input and keeps it only for the process; an existing `MODEL_API_KEY` also works. Open the same local address. Select **Missing dictionary key**, click **Preview what will be sent**, inspect it, then click **Send to Muse Ember** once. Check that the card cites the offending lookup and suggests one test before trying other examples. Check Billing separately to see actual charges/credits. Stop with Control-C.

The provider is Meta Model API Chat Completions, model `muse-ember-1.0`. One request per explicit send, no tools, history, or retry, 6 KB of source text and 600 completion tokens max. A local database caps the workbench at 25 live attempts, including unsuccessful requests. This is a request cap, not an account-wide dollar cap. The app requests `store: false`, doesn't save inputs, and removes some recognizable secrets and file paths. Review manually: redaction cannot find every secret and does not control Meta's retention policy. Do not paste customer data or sensitive code.

## Tests

```sh
python3 -m unittest -v
```

Eight tests exercise the local HTTP routes, concurrent attempt limits, redaction, one-use previews, provider failures, and cost receipts with fake model responses; they do not use credits.

## Verified live evidence

On November 28, 2026, the complete browser → local API → Meta Model API → rendered card → JSON download flow was verified with `muse-ember-1.0`. The unmodified downloaded receipt is [evidence/ember-live-dictionary.json](evidence/ember-live-dictionary.json): **237 input tokens, 209 completion tokens, estimated $0.0001282** using standard Ember rates. This is a token-based estimate, not a billed-spend claim. The submission includes Meta's usage screenshot separately.

A second genuine call appears in [evidence/ember-demo-dictionary.json](evidence/ember-demo-dictionary.json). Together: **474 input tokens, 438 completion tokens, 116 cached input tokens; estimated $0.000255264**. The filtered Meta Usage dashboard independently showed these token totals and two requests, with spend rounded to `$0.00`. The three-minute demo uses actual browser captures and synthetic narration.

After each successful UI live call, **Download prompt/token trace** exports the reviewed input, full fixed instructions, response, provider token counts, and estimated cost. The browser creates the download on request; the server does not persist pasted inputs or model outputs. Review exported files before sharing.

## Repository-scale research

The separate [research harness](bench/README.md) generated **720 candidate diagnostic cards** from **3,137 distinct public Python files** across CPython, Django, pandas, SciPy, scikit-learn, and SymPy. **585 cards matched the exact requested path, line, and source quote** and are included in the local catalog; **135 citation failures** are retained separately. A matching citation does not establish that the explanation or diagnostic is correct. Corpus code and model diagnostics were not executed.

The run made **24 real Muse Ember requests**, using **16,826,133 input tokens** and **94,291 completion tokens**. Research cost is estimated at **$5.187730416** using the applicable long-context and cached-token rates. Including the two UI calls, estimated Ember usage is **$5.187985680**. Official credit-consumption evidence accompanies the hackathon submission.

- [Catalog](evidence/source-catalog/catalog.jsonl), [excluded citations](evidence/source-catalog/rejected-citations.jsonl), and [usage ledger](evidence/source-catalog/summary.json).
- [Pinned source manifests](evidence/source-catalog/sources.json) and [third-party licenses](evidence/source-catalog/licenses).
- [Complete prompt, response, and token traces](https://github.com/moh831-x/traceback-coach/releases/download/hackathon-resubmission/source-catalog-traces.zip).

Search the accepted catalog without an API call:

```sh
python3 bench/find_card.py "ValueError format" --limit 3
```

The research CLI has its own explicit paid-run budget and is separate from the UI's 6 KB limit and 25-attempt cap. See [bench/README.md](bench/README.md) for methods, budget bounds, and limitations.

## Scope and original work

This repository contains the standalone workbench, request preview and redaction, one-use approval tokens, strict four-field response schema, local SQLite attempt cap, offline examples, tests, and evidence export developed during this hackathon. It does not include or claim the existing Zip1 production application. Development used OpenAI Codex assistance; Muse Ember supplies the live debugging cards. Muse Code was not used, so no Muse Code trajectory is claimed.

This is a bounded debugging tool with a fixed input/output workflow, not an open-ended chat interface. Suggestions can be wrong: inspect the cited evidence and run the diagnostic yourself. Known limits include heuristic redaction, a local attempt cap rather than account-wide spending enforcement, one active preview per server, and no repository context. The server binds only to localhost and uses Python's development HTTP server; it is intended for local use.

## License

MIT. See [LICENSE](LICENSE).

Model documentation: <https://dev.meta.ai/docs/muse-ember>. Event: <https://events.cerebralvalley.ai/e/muse-ember-hackathon>. Before submitting, review participant rules for AI-assisted development and disclose assistance if required. This project is not connected to production Zip1.
