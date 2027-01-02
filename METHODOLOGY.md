# What the numbers establish

Each study sets a task, a unit and a rule in `contract.json`. A candidate passes a unit only when the required checks pass together. Use [the catalog](benchmarks.json) to find the exact contracts, manifests and measurements. The [verifier](verify.mjs) and [receipt code](receipt.mjs) are inspectable.

## Paired comparisons

For the [multilingual study](evaluation/invoices-multilingual-20k/method.md), each row ties two parser outputs to one synthetic image and shared OCR. Regeneration instructions, hashes and field flags are published. Raw image files are regenerated locally. The mix of layouts, languages and simulated captures is experimental. It does not estimate a customer's document distribution.

A gain is a fail becoming a pass. A loss is a pass becoming a fail. A selector with perfect advance knowledge could accept the union of both pass sets, 2,015/20,000. That upper bound excludes combining fields. Testing a real selector requires an independent sample, an observable trigger and its cost.

## Cost before a switch

Divide all comparable batch spend by accepted units. Include failed attempts, retries, setup allocation, compute and review. Use the same currency and accounting window. If none pass, the ratio is undefined. Timings depend on the machine. Zero provider fees leave other costs unknown.

With positive spend and both routes eligible, the layout-aware parser breaks even at a batch cost ratio of 1,790 / 1,370 ≈ 1.3066. This is a sensitivity calculation. At a hypothetical 90% acceptance floor both routes fail, whatever their price.

## Reproduction and limits

The other synthetic samples comprise 20 units each. A single changed document shifts the rate by five percentage points. The receipt sample uses the 95 CORD test images with an annotated total. Check tool versions, rasterization, adapters and execution errors before attributing a difference to a tool. Never add replications to sample size or use these results as paid production outcomes.

[Study index](BENCHMARKS.md) · [Replication guide](CONTRIBUTING.md) · [Loopdose](https://loopdose.com)
