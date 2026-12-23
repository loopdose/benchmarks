// Thin local bridge to the canonical branch protocol. No duplicate rules.
import { readFileSync } from 'node:fs';
import { validateContract } from '../../contract.mjs';
import { verifyRun } from '../../verify.mjs';
import { buildReceipt, contractFingerprint } from '../../receipt.mjs';

const request = JSON.parse(readFileSync(0, 'utf8'));
const contract = validateContract(request.contract);
if (request.op === 'fingerprint') {
  console.log(JSON.stringify(contractFingerprint(contract)));
} else if (request.op === 'measure') {
  const verification = verifyRun(contract, request.items);
  const receipt = buildReceipt({ contract, verification, capability: request.capability,
    mode: 'synthetic_benchmark', costs: {provider: 0, compute: null, review: null, correction: 0, other: 0, setup: null},
    retries: request.retries, latency_ms: request.latency_ms });
  console.log(JSON.stringify({verification, receipt}));
} else { throw new Error('Unsupported operation'); }
