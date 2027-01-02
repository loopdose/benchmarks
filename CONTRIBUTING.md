# Contribute evidence

An independent reproduction is useful even if the score is unchanged. [Start locally](QUICKSTART.md). Open a GitHub issue with the following information or use the [invoice discussion](https://huggingface.co/datasets/Loopdose/document-tool-benchmarks/discussions/1) for the 20-PDF study.

- Study ID, commit and contract hash
- Tool versions, operating system, settings and exact command
- Attempted and accepted counts, changed fields and execution errors
- Cost scope, including unknowns, and any decision the result actually changed

Reports are public under your account. Share only permitted aggregate facts. Exclude credentials, private identifiers, customer files and third-party images. Do not post automatically.

## Proposing a change

Keep published paths, references, failures and old results intact. Put new measurements in a distinct version with provenance and redistribution terms. Include deterministic reproduction steps and document any changed rule. Keep fictional examples separate.

Run `python scripts/check.py` and review any drift. Only regenerate the index with `python scripts/catalog.py --write` after checking the source evidence. Review `git diff` and run `python scripts/check_online.py` before a release. Cite the revision using [CITATION.cff](CITATION.cff). Code is MIT and Loopdose data is CC BY 4.0.
