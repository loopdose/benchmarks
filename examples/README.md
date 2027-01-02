# Two decisions to reproduce

- [Choose by cost after applying a quality floor](decision.mjs). Run `node examples/decision.mjs --minimum 0.80` from the root. The [five fictional tickets](../evaluation/ticket-routing/batch.json) make it possible to inspect every decision.
- [Check whether another route can rescue failed tables](fallback.py). Run `python examples/fallback.py`. It joins successful document IDs for two measured extractors. Zero additional passes means switching whole outputs cannot repair those failures.

[Try the invoice queries](../queries/) · [Home](../README.md)
