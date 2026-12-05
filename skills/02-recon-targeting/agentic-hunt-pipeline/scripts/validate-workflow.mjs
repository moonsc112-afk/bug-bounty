import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const validationPath =
  process.env.OPEN_KRITT_VALIDATION ||
  'E:/audit/open-kritt-evm/repo/backend/src/lib/validation.js';
const file = process.argv[2];

if (!file) {
  console.error('Usage: node validate-workflow.mjs <workflow.json>');
  process.exit(2);
}

const mod = await import(pathToFileURL(validationPath).href);
const raw = JSON.parse(readFileSync(file, 'utf8'));
const body = raw.workflow ?? raw;

try {
  const result = mod.validateWorkflow(body);
  console.log(JSON.stringify({
    ok: true,
    name: result.name,
    maxDepth: result.maxDepth,
    levels: result.levels.map((level) => ({
      depth: level.depth,
      consumesAll: level.consumesAll,
      steps: level.steps.length,
      keys: Object.keys(level.outputFormat),
    })),
  }, null, 2));
} catch (error) {
  console.log(JSON.stringify({ ok: false, errors: error.errors ?? String(error) }, null, 2));
  process.exitCode = 1;
}
