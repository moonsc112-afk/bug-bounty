# SUBACK versus delivery

Lab result that motivates the `--require-publish` mode.

## Environment

- Mosquitto 2.0.18 on Ubuntu 24.04 (WSL).
- Probe: `scripts/mqtt_suback_probe.py`, Python stdlib.
- All tests on 127.0.0.1, no external broker.

## Result

| Test | SUBACK | Delivery | Verdict |
|---|---|---|---|
| allow_prescreen | 0 granted | no | GRANTED |
| allow_delivery | 0 granted | yes, 27 bytes discarded | GRANTED |
| deny_cross | 0 granted | no | INCONCLUSIVE |
| deny_own | 0 granted | yes, 21 bytes discarded | GRANTED |
| tls_prescreen | 0 granted | no | GRANTED |

In `deny_cross`, the ACL allowed user `probe` only `own/#`. The broker still
returned SUBACK code 0 for `other/state`, then did not deliver the canary
published by user `tenantb`. The log shows `Sending SUBACK to lab-a3` and no
delivery line. Evidence JSON: `publish_packets_discarded: 0`.

In `allow_delivery`, the broker had no ACL. The same canary was delivered and
the probe recorded one PUBLISH, 27 bytes discarded, `delivery_observed: true`.
No canary string appeared in any evidence JSON.

## Consequence

A SUBACK grant alone is a false-positive candidate. Report only when delivery
between two tenants you own is observed. On a broker that grants and filters
silently, the correct verdict is INCONCLUSIVE.

## Self-test

```text
[allow] verdict=GRANTED codes=[0] discarded=0 pass=True
[deny] verdict=DENIED codes=[128] discarded=0 pass=True
[leak] verdict=GRANTED codes=[0] discarded=1 pass=True
[grant_no_delivery] verdict=INCONCLUSIVE codes=[0] discarded=0 pass=True
SELFTEST PASS
```
