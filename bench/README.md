# Source-grounded diagnostic catalog

This is a separate research harness alongside the small-input Traceback Coach UI. It uses Muse Ember's long context to turn public Python source snapshots into candidate debugging reference cards. It does not run the source, reproduce a bug, execute a suggested diagnostic, or establish that a model explanation is correct.

`prepare_sources.py` downloads source snapshots from CPython, Django, pandas, SciPy, scikit-learn, and SymPy. It reads `.py` files as text without importing them and records commit IDs and archive hashes. Source licenses accompany the results. The six snapshots are attributed in the results' `sources.json`.

`source_catalog.py` groups disjoint source files, interleaves projects, and selects up to 30 `raise` or `assert` sites from each batch using Python's AST parser. Ember receives the source files and the target paths and line numbers, and returns structured diagnostic cards. Each paid call preserves the exact request, response, token usage, and estimated cost in a compressed trace. The harness counts input tokens before generation and reserves a conservative maximum cost for requests in flight. It uses at most two workers, throttles token volume, makes no automatic generation retries, and stops starting work when the target is reached. Its budget covers this harness and the two initial UI calls; it cannot control other account activity.

`export_catalog.py` includes a card in the searchable catalog only when its target ID, path, line number, and quoted source line all match the supplied source. Rejected citations remain in a separate file and the original responses remain in the traces. This mechanical citation check is **not a semantic accuracy score**. Read each diagnostic before using it.

Search the published catalog locally with no API call:

```sh
python3 bench/find_card.py "ValueError format" --limit 3
```

To create a new paid research run, first prepare a separate directory:

```sh
python3 bench/prepare_sources.py --out /tmp/traceback-research
python3 bench/source_catalog.py --corpus /tmp/traceback-research --out /tmp/traceback-research --live --target-usd 5.08 --max-usd 5.60
python3 bench/export_catalog.py --run /tmp/traceback-research --out /tmp/traceback-catalog
```

The runner uses an existing `MODEL_API_KEY`, or asks for the key with hidden input. This example is a paid run targeting about $5.08, with at most $5.60 of estimated usage, rather than a free test. Unresolved requests stop resumption until their usage is reconciled. Published prices distinguish short and long context and cached tokens; the ledger accounts for those tiers. Confirm billed spend on Meta Usage.

Each preparation downloads current source commits. The published run's manifests and compressed request archive identify the exact snapshots used in that run. The research does not send private repositories or user tracebacks. The UI's 6 KB input limit, explicit preview/send flow, and 25 local live-attempt cap are independent of this paid command-line research tool.
