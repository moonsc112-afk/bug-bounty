---
name: native-code-vuln-reproduction
description: "Use for native C/C++ PoCs: harness first, ASan on binary."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [BugBounty, Native, ASan, Reproduction, Robotics]
metadata:
  hermes:
    tags: [BugBounty, Native, ASan, Reproduction, Robotics]
---

# Native code vulnerability reproduction

## When to use

C/C++ native services and libraries (ROS 2 nodes, daemons, parsers, firmware)
where the candidate is an out-of-bounds read/write, an attacker-controlled
index or loop bound, an unchecked size relationship, or an assert-only guard.
For web/API bugs use `web-api-bounty-hunt`; for on-chain EVM work use
`foundry-audit-harness`; for harness ground-truth scoring use
`bug-bounty-harness-engineering`.

Apply the positive-control and coverage-ledger rules from `redteam-mindset`;
this skill covers only the native reproduction path.

## Procedure, in order

1. **Pin the primitive from source.** Name the exact callback, the exact sink
   line, and the message field that reaches it. Trace the field through any
   conversion (array index, loop bound, allocation size, cast to int). Note
   which guards are `assert`-only, because those disappear in Release.
2. **Build a minimal harness before building the service.** Copy the vulnerable
   function or loop into a small C/C++ program that uses the *real* message or
   struct type. Compile with AddressSanitizer. This turns payload search into
   seconds instead of full rebuilds and attributes the crash to the function,
   not to transport wiring. If the package ships a gtest fixture that already
   instantiates the real class, extend that fixture for the class-level proof
   and keep the standalone harness for value sweeps.
3. **Sweep the value classes, one process per class.** Start with a well-formed
   input (positive control), then non-finite, huge finite, and mixed finite
   values where only part of the distribution crosses an int or bound limit.
   Record which class reaches the intended sink and which trips an earlier,
   different bug. Keep the raw per-class output.
4. **Build the real target with ASan and production assertions off.** Use the
   same sanitizer flags on the package under test. Disable test targets when
   their dependencies are absent, and silence unrelated `-Werror` from newer
   libstdc++ headers so the vulnerable code compiles. Build the dependency
   stack from the same source revision when versions must match.
5. **Drive the real entry point with a separate attacker process.** Isolate the
   bus with a domain ID or port, wait until the publisher sees a subscriber
   before sending the first packet, and keep the victim side read-only apart
   from its own logs. Bring up any lifecycle/TF preconditions the node needs
   to reach the callback.
6. **A/B against the patched release when claiming a bug is still open.** Read
   the shipped validator or guard itself, then run the same harness and the
   same live payload against both versions. A fix that filters one value class
   is not a fix for the whole input class.
7. **Capture evidence that survives a review.** Full ASan stack frame with file
   and line, allocation site, positive-control output, exact commands, exact
   payload values, and the patched-version comparison. Store raw logs beside
   a short report in the target workspace. Write the report in casual
   Indonesian with no em-dashes, deliver files with `MEDIA:` links, and end with
   a short numbered option list; the operator answers with numbers, or with
   "do all", in which case every option is finished in the same pass and the
   independent ones run in parallel as delegated workstreams. Then write the
   durable note.

## Pitfalls

- Run a known-good input through the identical harness loop before believing a negative result. WHY: a harness that never reaches the sink always survives and reads as a refutation.
- Sweep finite values as well as NaN and infinity when reproducing a published advisory. WHY: non-finite inputs often trip an earlier parser bug, and a fix that filters non-finite values can leave finite ones reaching the same sink.
- Compile with assertions disabled when the target sink sits behind an `assert`; build a separate assert-enabled run if you want to show the debug tripwire too. WHY: production builds strip asserts, so an assert abort is not the memory effect a release build produces.
- Prefer a standalone harness of the vulnerable function with the real message type before building the whole service. WHY: payload classes differ in subtle ways and a full-service rebuild per guess wastes the whole session.
- Wait for the subscriber to be matched before publishing the first packet on a discovery-based bus. WHY: volatile messages sent during discovery are dropped, so a correct payload looks ineffective.
- Isolate the PoC on its own domain or port and run the attacker as a separate process with no security credentials. WHY: it demonstrates the trust boundary instead of measuring a same-process call.
- Treat ASan silence at a shared-library boundary as detector-limited, not as safety. WHY: only translation units built with the sanitizer are instrumented, so a read performed inside a prebuilt library (a Time or string operator taking a reference into your object) never appears, and the uninitialized bytes it consumes usually throw before any instrumented store runs.
- When a harness must include a newer upstream header than the installed distro, put that include dir first and compile the upstream `.cpp` files that define symbols the installed library predates. WHY: the newer header compiles against the older runtime but the link fails on symbols such as `systemClockNow`, and an unpinned include path silently picks the distro header instead of the one under test.
- Re-open every file:line a delegated sweep reports and check ordering, not just existence. WHY: reachability usually rests on the validation call sitting later in the same function, and a child that only greps the line can report a guard that actually runs first.
- Extend the package's own gtest fixture instead of transplanting the vulnerable loop when one exists. WHY: the fixture already moves the object through init, configure, activate, interface assignment, and `update()`, so the crash lands in the shipped class with a maintainer-usable regression test; add a second case that publishes on the real topic when the subscription callback is the entry point, which separates "the function is vulnerable" from "a publisher reaches it".
- Never `#define private public` to reach a private layout. WHY: the macro rewrites access inside every standard header included afterwards and fails on `sstream` redeclared with different access; use a diagnostic copy of the header or memcpy a real object instead.
- Report a silent out-of-bounds read as detector-limited, not as harmless. WHY: an adjacent mapped heap page keeps the process alive while the read is still outside the allocation.
- Bracket self-matching tokens when killing lab processes by pattern. WHY: a pattern that also appears in the runner's own command line kills the runner before evidence is written.
- Compare sibling message types when one has a validator and another does not. WHY: shared validators are often added for one type only, and the unvalidated sibling becomes the live entry point.
- Before reporting a fuzz crash, check that the crashing type is on a production path. A recursive pointer on a test-only fixture proves a generator hardening gap, not a node crash. WHY: a generated test struct can nest without limit while production state types are often acyclic, so the same stack overflow becomes a false-positive report.
- Re-run a delegated workstream's exact crash command and verify the input hash before carrying its claim into the report. WHY: the child's summary is self-reported, while the rerun and the matching corpus hash are the evidence a reviewer can check.
- Before building a PoC for an `assert`-only bound, read the accessor that produced the value and its error path. WHY: a helper that throws on invalid input can never hand the assert a bad value in a release build, so the assert is redundant and a full instrumented build is wasted; only a helper that returns a sentinel (`-1`, `0`, `nullptr`) leaves the sink reachable.
- Confirm a release tag is actually vulnerable by reading the guard file inside that tag, not by the affected-version string. WHY: a tag can be cut after a backport and a shallow clone hides the history, so version metadata and code disagree and the wrong revision gets built.
- Search the upstream tracker for the sink symbol before writing a disclosure, and check whether the fix already sits on the default branch. WHY: when the default branch is fixed but the shipped distro is not, the honest deliverable is a backport request, not a novel advisory, and calling it new costs credibility with the maintainers who merged it.

## Support files

ROS 2 / colcon build flags, harness CMake, attacker pattern, and WSL invocation
recipe: `references/ros2-native-lab.md`.
