# BAC tooling

Use the matrix skill for active verification. The proxy tools below are for the passive first
pass.

| Tool | Type | Cost | Best at | Limits |
|---|---|---|---|---|
| Autorize (Burp) | passive extension | free | replaying every proxied request with low-priv/no-auth contexts | dynamic-response false positives, no ownership semantics |
| AuthMatrix (Burp) | active matrix | free | explicit role x request matrix for critical endpoints | manual setup, last update Mar 2024 |
| Caido + Autorize/AuthMatrix plugins | proxy + plugins | Basic free, Individual $20/mo | lighter proxy, modern UI, HTTPQL | smaller plugin ecosystem, Basic limits (2 projects, 3 plugins) |
| Argus + `access-control-testing` | local AI agent | free, 11.7 GB model | planning, custom scripts, lab practice | no passive proxy capture, slow on small hardware |
| `E:/audit/bac-lab` | local lab | free | dry-running the workflow against 7 planted bugs | synthetic target only |

Workflow: passive sweep with Autorize/Caido, structured matrix with AuthMatrix, active
verification and evidence with the matrix skill.
