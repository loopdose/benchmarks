# Reading Loopdose evidence as an agent

1. Pin a commit. Load [benchmarks.json](benchmarks.json) and require `schema_version == 1`. Resolve paths from the repository root. `examples` are fictional.
2. Select a study by task, unit and input type. Verify SHA-256 on the contract and evidence files. Read the actual acceptance fields and tolerances before comparing candidates.
3. Keep `separate_run` distinct. Never pool its denominator with the original. For row-level invoice analysis run `python queries/run.py`. It returns three arrays in [query order](queries/).
4. Filter by the operator's acceptance minimum, then compare full spend per accepted outcome only when known on both sides. Return **insufficient evidence** if neither qualifies or comparable costs are missing. Never convert null to zero.
5. Cite repository, revision, path, candidate, numerator, denominator, missing costs and any material regressions. Use a reviewed sample of the operator's task before recommending a switch.

For further lookup use the [Loopdose quickstart](https://loopdose.com/quickstart.md). The MCP endpoint `https://loopdose.com/mcp` speaks JSON-RPC. Use the documented read-only route for discovery. Keep customer documents, outputs and identifiers local. No posting or external write is needed.

[Reproduce locally](QUICKSTART.md) · [Evidence boundaries](METHODOLOGY.md)
