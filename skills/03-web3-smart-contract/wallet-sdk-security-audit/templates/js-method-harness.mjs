// Stub-import harness for a dependency-heavy ESM module.
// Copy this file next to the target repo, fill CONFIG, run with node.
// It executes the REAL method body while the repo's deps stay uninstalled.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const CONFIG = {
  // Absolute path to the source file under audit.
  source: 'E:/audit/<target>/<repo>/src/<file>.js',
  // Each entry: [regex matching the import line, replacement text].
  // Replace the import with an inert class, const, or function stub.
  replacements: [
    [/^import \{ Base \}.*$/m, 'class Base { constructor () {} }'],
    [/^import \{ helper \}.*$/m, 'const helper = () => { throw new Error("stub") }']
  ],
  // Named export to import from the transformed copy.
  exportName: 'default',
  // Prototype method to exercise.
  method: '_verifyTransaction',
  // Cases: [name, args array, expected: 'accept' | 'reject'].
  cases: [
    ['control that must be accepted', [{ to: '0xrouter', data: '0xdeadbeef', value: 0 }], 'accept'],
    ['negative control that must throw', [{ to: '0xother', data: '0xdeadbeef', value: 0 }], 'reject']
  ]
}

const here = dirname(fileURLToPath(import.meta.url))
let src = readFileSync(CONFIG.source, 'utf8')
for (const [pattern, replacement] of CONFIG.replacements) src = src.replace(pattern, replacement)

const buildDir = join(here, '.harness-build')
mkdirSync(buildDir, { recursive: true })
const builtPath = join(buildDir, 'target.mjs')
writeFileSync(builtPath, src)

const mod = await import(pathToFileURL(builtPath).href)
const Target = mod[CONFIG.exportName]
const fn = Target.prototype[CONFIG.method]
if (typeof fn !== 'function') throw new Error(`No prototype method ${CONFIG.method}`)

const results = CONFIG.cases.map(([name, args, expected]) => {
  try {
    // `.call({}, ...)` works when the method does not read instance fields.
    // If it does, construct the object with a minimal fake `this` instead.
    const out = fn.call({}, ...args)
    return { case: name, expected, result: 'ACCEPTED', out }
  } catch (e) {
    return { case: name, expected, result: 'REJECTED', reason: e.message }
  }
})

console.log(JSON.stringify(results, null, 2))
