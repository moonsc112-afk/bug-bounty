# Ruby Marshal and Psych: gated versus ungated dispatch

Use when a Ruby target carries serialized data: `Marshal` cookies or cache,
`YAML.unsafe_load`, `Rails.cache`, job payloads, or an `erb`/`activesupport`
stack. The point of this note is one distinction that decides whether a class is
usable as a gadget at all, and one 2026 CVE that turns a deserialization guard
into a code-execution path. Source read here:
`CarterPerez-dev/Cybersecurity-Projects` ->
`PROJECTS/beginner/deserialization-gadget-lab` (AGPL-3.0, gem `marshalsea`),
docs `learn/01-CONCEPTS.md`. The lab claims execution-verified tables on Ruby
3.0.7 through 4.0.6; this note repeats its claims, it did not re-run them.

## The gate

```
GATED    the deserializer calls respond_to?(m, true) FIRST
         false -> TypeError, chain dead
UNGATED  the deserializer calls the method directly
         method_missing catches it for free
```

Verified table for `Marshal.load` (lab doc lines 145-153):

| Method | Gated? | Trigger |
|---|---|---|
| `marshal_load(data)` | gated on `respond_to?(:marshal_load, true)` | object dumped via `marshal_dump` (U tag) |
| `_load(str)` | gated, on the singleton class | object dumped via `_dump` (u tag) |
| `respond_to_missing?` | it is the gate | called before the two above; itself reachable |
| `method_missing(m)` | inherits the gate | fires only if `respond_to_missing?` answered true |
| `hash` | **UNGATED** | object is a Hash key, or nested in an Array or Set used as a key |
| `eql?` | **UNGATED** | hash-bucket collision between two keys |
| `<=>` | **UNGATED** | `Range#marshal_load` validates endpoints, so both ends of a bounded Range fire |

Negative list, equally useful: `Marshal.load` never calls `to_s`, `to_str`,
`to_ary`, `to_hash`, `inspect`, `==`, `coerce`, `each`, `call`, `<<`, `+`,
`length`, `freeze`. A real universal chain uses
`Gem::RequestSet::Lockfile#to_s`, but that is a link called by another gadget,
not an entry point. Treating links as entry points is the standard scanner false
positive.

## Psych is not Marshal

For `YAML.unsafe_load`: `init_with` is a **soft gate** (an ordinary
`respond_to?` call, so `method_missing` intercepts it), while `hash`, `==` and
`[]=(k, v)` are ungated. A fully method-erased proxy class is a valid YAML entry
point and an invalid Marshal entry point. Score entry points per format; the
sets are not nested.

## Allowlist position decides whether it is a veto

- `Marshal.load` accepts only `proc` and `freeze:`. `permitted_classes:` is a
  `JSON` keyword and raises `ArgumentError: unknown keyword` on Marshal.
- A `proc` allowlist runs **after** the object is rebuilt and its hook has
  already fired. The lab demonstrates a proc that blocks `Inner` and still sees
  `Inner#marshal_load RAN`. That is an autopsy, not a veto.
- Psych's allowlist checks the tag **before** revival, so it is a real veto.
  Same intent, opposite outcome, decided by where the check sits.

Audit rule: for any deserialization guard, read the order. Tag or class check
before instantiation is a control; a callback, filter or proc after
instantiation is logging.

## CVE-2026-41316 (ERB @_init bypass)

Published 2026-04-21 by ruby-lang. ERB ships an `@_init` guard meant to stop
code execution when an ERB object is rebuilt by `Marshal.load` on untrusted
data. `def_module`, `def_method` and `def_class` evaluate the template source
without checking that guard, and `def_module` takes no arguments, which makes it
trivial to place in a gadget chain.

- Scope: any Ruby app that calls `Marshal.load` on untrusted data **and** has
  both `erb` and `activesupport` loaded. That is every Rails app, plus tools
  using Marshal for cache, import or IPC, plus pre-7.0 Rails cookie sessions.
- Fixed in erb 4.0.3.1, 4.0.4.1, 6.0.1.1, 6.0.4 and later.
- Lab chain name: `erb-def-module`, vector `hash`, requires activesupport, uses
  `ActiveSupport::Deprecation::DeprecatedInstanceVariableProxy`.
- Advisory: `https://www.ruby-lang.org/en/news/2026/04/21/erb-cve-2026-41316/`

## Hunt checklist for a Ruby target

1. Fingerprint `erb` and `activesupport`/Rails versions from `Gemfile.lock`,
   `/usr/lib/ruby/gems`, or the app's `vendor/bundle`. An erb below the fixed
   versions plus any `Marshal.load` on attacker data is the CVE.
2. Find the sink: `Marshal.load`, `Marshal.restore`, `Rails.cache.fetch` with a
   serializer of `Marshal`, session store, `ActiveJob::Arguments`, `YAML.load`,
   `YAML.unsafe_load`, `Psych.load` with permitted classes.
3. List gadget classes present: activesupport deprecation proxies, `erb`,
   `gem` internals, `rack`, `activerecord`. Availability is classpath-bound.
4. Prefer entry points that work through ungated dispatch (`hash` on a Hash
   key, `<=>` on Range endpoints) when the target's classes only define those.
5. Do not hand-edit Marshal bytes; generate the object with the same library
   version and reserialize. Length bytes are not human territory.
6. Prove with a benign marker or DNS callback only, on an authorized target,
   and stop at the first proof.

## Severity note

A working Marshal chain on a cookie, cache or job payload is RCE. But modern
Rails (7.0+) no longer uses Marshal for cookies, and an `erb` patched to the
fixed versions closes CVE-2026-41316. Fingerprint before claiming the chain:
version mismatch is the top false negative and the top false positive in this
class.
