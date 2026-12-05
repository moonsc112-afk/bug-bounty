---
name: mqtt-topic-acl-probe
description: Use when proving MQTT topic ACL gaps safely.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [MQTT, IoTSecurity, BugBounty]
    related_skills: [robotics-software-fuzzing, web-api-authz-matrix]
---

# MQTT Topic ACL Probe

## When to use

A broker is suspected of missing per-tenant topic ACLs, for example an IoT cloud where one authenticated token can subscribe to another device's namespace.

## Core lesson

SUBACK is not proof. Mosquitto 2.x returns SUBACK granted (0x00) even when the ACL blocks delivery, then silently drops messages. A grant-only report is a false-positive risk. Prove delivery between two tenants you own.

## Procedure

1. Scope and authorization: only accounts and devices you own. Get written permission when the program requires it for hardware.
2. Positive control: subscribe to your own topic, publish a benign canary from your own client, confirm delivery.
3. Pre-screen: send one SUBSCRIBE for one filter outside your namespace. Record the SUBACK codes. Do not enumerate, and do not start with `#`.
4. Delivery test: account A subscribes to B's topic, B publishes a benign canary, A observes the PUBLISH. That is the proof. If no PUBLISH arrives, the verdict is INCONCLUSIVE, not GRANTED.
5. Capture only the broker host, client id hashes, masked topic, SUBACK codes, delivery yes or no, and byte count. Never store payload.
6. Stop, disconnect, and delete logs after submission.

## Rules

- No wildcard enumeration, no batch pulls, no third-party data.
- Minimum necessary and data no-landing. A good model is DJI DSRC announcement-42.
- One subscription per test, rate limited, stop on 429 or 403.

## Tool

`scripts/mqtt_suback_probe.py` is stdlib only. It supports `--require-publish`, masks topics and client ids, discards payloads, and self-tests allow, deny, leak, and no-delivery cases.

```bash
python mqtt_suback_probe.py --self-test
python mqtt_suback_probe.py --host <broker> --port 8883 --tls \
  --client-id lab --username <own> --topic '<namespace>/state' \
  --watch 6 --require-publish --out evidence.json --i-confirm-owned-account
```

Exit codes: 0 granted and delivered, 2 denied, 3 error, 4 inconclusive.

## Pitfalls

- A broker can grant SUBACK and filter at delivery. Do not report a grant alone.
- A broker can deliver a retained message immediately. Close after the first PUBLISH and do not read the body.
- TLS, client certificates, or custom auth may be required. `--insecure` is for a local lab only.
- If the program forbids touching other users' data, two of your own accounts are the only valid cross-tenant proof.
