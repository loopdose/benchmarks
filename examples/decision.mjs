// Local, fictional ticket costs. No network calls, execution or purchase.
import fs from 'node:fs';
import { verifyRun, costPerAccepted } from '../verify.mjs';

const file = new URL('../evaluation/ticket-routing/batch.json', import.meta.url);
const {contract, tickets, runs} = JSON.parse(fs.readFileSync(file, 'utf8'));
const args = process.argv.slice(2);
if (args.length && (args.length !== 2 || args[0] !== '--minimum' ||
    !/^(?:0?\.\d+|1(?:\.0+)?)$/.test(args[1]))) {
  throw Error('Usage: node examples/decision.mjs [--minimum 0.90]');
}
if (args.length) contract.acceptance.min_acceptance_rate = Number(args[1]);
if (!tickets.length || new Set(tickets.map(t => t.id)).size !== tickets.length ||
    tickets.some(t => !t.id || !t.reference)) throw Error('Invalid ticket set');

const routes = Object.entries(runs).map(([id, run]) => {
  const items = tickets.map(t => ({
    id: t.id, reference: {queue: t.reference}, output: {queue: t[id] ?? null}
  }));
  const {attempted, accepted, meets_minimum} = verifyRun(contract, items);
  const costs = run.batch_costs_usd_micros;
  const keys = ['provider', 'review', 'compute', 'correction', 'setup', 'other'];
  if (Object.keys(costs).length !== keys.length ||
      !keys.every(k => Number.isSafeInteger(costs[k]) && costs[k] >= 0)) {
    throw Error('Incomplete or invalid costs. Do not rank these routes.');
  }
  const total = keys.reduce((s, key) => s + costs[key], 0);
  return {id, attempted, accepted, meets_minimum, retries: run.retries,
    batch_usd: total / 1e6, usd_per_correct: costPerAccepted(total / 1e6, accepted)};
});
const eligible = routes.filter(r => r.meets_minimum && r.usd_per_correct !== null)
  .sort((a,b) => a.usd_per_correct - b.usd_per_correct);
console.log(JSON.stringify({kind:'fictional_example', minimum:contract.acceptance.min_acceptance_rate,
  routes, selected:eligible[0]?.id ?? null}, null, 2));
