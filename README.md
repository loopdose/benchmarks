# Loopdose benchmarks for document extraction

**Would you switch workflows before paying for the next batch?** Set the acceptance rule, compare both routes on the same inputs and count what gets worse as well as what gets better. Loopdose helps agents and operators decide when a change is worth making.

[Run a decision](QUICKSTART.md) · [Browse the evidence](BENCHMARKS.md) · [Agent catalog](benchmarks.json) · [Query the data](queries/) · [Contribute a replication](CONTRIBUTING.md)

[![Of 20,000 synthetic invoices, 1,790 passed all five checks, 13,130 matched the total but missed another field, and 5,080 missed the total.](assets/invoice-checks.svg)](evaluation/invoices-multilingual-20k/)

## When the invoice total is right, what else can go wrong?

The layout-aware parser got **14,920 totals** right. Among those, **88%** had at least one error in supplier name, VAT ID, invoice number or date. Both parsers saw the same Tesseract text across six languages and four simulated capture conditions.

Switching parsers fixed 645 whole invoices and broke 225 that previously passed. **French alone gained 523 passes, more than the overall gain of 420.** Without French, the switch lost 103 net passes. Both parsers missed every Portuguese supplier because of a shared suffix rule. Check the mix of work before using a global average.

[Open 20,000 rows on Hugging Face](https://huggingface.co/datasets/Loopdose/document-tool-benchmarks/viewer/invoices-20k) · [Download Parquet](https://huggingface.co/datasets/Loopdose/document-tool-benchmarks/resolve/47f82d17e82001a2e2086b19bdec06b08aef6ee3/paired.parquet) · [Run the SQL](queries/decision.sql) · [Rebuild the images](evaluation/invoices-multilingual-20k/method.md)

## Try a decision in one minute

From a checkout with Node.js 22+, run the fictional [ticket-routing example](evaluation/ticket-routing/). No account, package installation or network request is needed.

```sh
node examples/decision.mjs
node examples/decision.mjs --minimum 0.80
```

| Route | Correct | Batch cost | Cost per correct ticket | At 90% | At 80% |
| --- | ---: | ---: | ---: | --- | --- |
| A | 4/5 | $0.028 | $0.007 | Fails | Selected |
| B | 5/5 | $0.060 | $0.012 | Selected | Qualifies |

The two runs differ only in the minimum you set. These are illustrative costs. For a real comparison, [check your own runs locally with the SDK](https://github.com/loopdose/loopdose/blob/main/README.md#check-your-own-runs). If no route qualifies, keep the decision open.

## Test sets and scoring rules

| Evidence | Inputs | Decision to investigate |
| --- | ---: | --- |
| [Multilingual invoices](evaluation/invoices-multilingual-20k/) | 20,000 synthetic images | Does a parser switch help in your languages? |
| [PDF invoices](evaluation/invoices-pdf-v1/) | 20 synthetic PDFs | When should text extraction fall back to OCR? |
| [PDF tables](evaluation/tables-pdf-v1/) | 20 synthetic PDFs | Can a second extractor rescue the first one's failures? |
| [Office documents](evaluation/docs-to-text-v1/) | 20 synthetic files | Does conversion preserve facts outside the body? |
| [CORD v2 receipts](evaluation/receipts-cord-v1/) | 95 real receipt photos | Does page segmentation change total extraction? |

The five datasets have different inputs and rules. [Compare scores within each study](BENCHMARKS.md). The ticket example is separate.

## PDF invoice OCR benchmark

On 20 PDFs, text first with OCR fallback took 5.31 seconds versus 8.22 for OCR alone. Both passed 20/20 under the original three-field rule. Compute, setup and review costs were unmeasured. [See the original comparison](evaluation/invoices-pdf-v1/comparison.json) and [work through the cost assumptions](https://github.com/loopdose/loopdose/blob/main/docs/invoice-ocr-cost-per-correct-result.md).

### Recheck a different version or acceptance rule

In the [separate Tesseract 5.5.0 run](evaluation/invoices-pdf-v1/comparison-tesseract-5.5.0.json), 20/20 totals were correct and 17/20 invoices passed all three fields. At a 90% minimum you need 18. The environment also changed, so the version alone cannot explain the difference.

## Run it

[Start locally](QUICKSTART.md) or [connect an agent](AGENTS.md). Use the [Loopdose Skill](https://loopdose.com/skills/loopdose/SKILL.md) with your own reviewed outputs or the [read-only MCP instructions](https://loopdose.com/quickstart.md) for evidence lookup. Neither action requires purchasing a service.

## Limits

These studies measure particular versions and rules. Full cost per accepted result is unknown across the document sets. A zero provider fee cannot establish savings. [Methodology and limitations](METHODOLOGY.md) · [Independence policy](https://loopdose.com/independence.md)

## Live results

[Hugging Face](https://huggingface.co/datasets/Loopdose/document-tool-benchmarks) preserves 13 historical aggregate rows in `default/train` and 20,000 paired invoice rows in `invoices-20k/test`. The historical export includes the separate Tesseract 5.5.0 run and only the single-block CORD result. GitHub includes both CORD modes. Keep these samples separate. [Report an independent reproduction](CONTRIBUTING.md) or [describe a real reuse](https://github.com/loopdose/loopdose/issues/new?template=reuse.md) without private inputs.

## Data credits

The real receipt sample uses [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) by Park et al., NAVER Clova (2019), under CC BY 4.0. Images are not redistributed. The [manifest](evaluation/receipts-cord-v1/manifest.json) records eligible references and hashes.

## Licence

Loopdose code is [MIT](LICENSE). Loopdose data and results are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Loopdose and link to this repository. Third-party material retains its own terms. [Citation metadata](CITATION.cff)
