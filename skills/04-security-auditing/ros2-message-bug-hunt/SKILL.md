---
name: ros2-message-bug-hunt
description: "Use when auditing ROS 2 packages for message-driven bugs."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [security, ros2, cpp, asan, memory-safety]
    related_skills: [native-code-vuln-reproduction, finding-validation-gate, redteam-mindset]
---

# ROS 2 message bug hunt

## When to use

Auditing ROS 2 packages (nav2, ros2_control, message_filters, image_transport, tf2, driver stacks) for bugs reachable from a topic or service message: out-of-bounds indexing, message-derived sizes, unbounded caches, uncaught exceptions. Also use when a sweep of several packages must produce a ranked candidate list rather than one-off leads.

Gate first, always: latest default branch, dedup upstream, then PoC. Most leads an ad-hoc sweep produces are already fixed on main, and a consumer that missed the fix is a backport request, not a novel advisory.

## 1. Sweep a package

1. Fetch the default branch, never a tag: `https://codeload.github.com/<org>/<repo>/tar.gz/refs/heads/<branch>`. Branch names vary (`ros2`, `master`, `rolling`); read it from the repo API. Record the HEAD commit with the GitHub commits API for the report.
2. Enumerate every `create_subscription<T>` and keep the array-bearing types: `JointState`, `JointTrajectory`, `TFMessage`, `PointCloud2`, `Image`/`CompressedImage`, `DynamicInterfaceGroupValues`, `DiagnosticArray`.
3. For each callback check four things: is the array length validated; is an index from one array used on another; is a container resized or allocated from a message field; does the loop bound come from a different array than the one indexed.
4. Quote `file:line` from the downloaded source for every candidate. Drop anything you cannot quote. Zero candidates is a valid, useful result.
5. Dedup before calling anything new: GitHub issues/PR search on the symbol and on the message type (code search needs auth). Read the package's test tree too: a test that asserts the failure is intended behaviour and kills the report.

Known shapes that keep paying:

- `for (i < a.size()) b[i]` with no `a.size() == b.size()` check.
- `.at(i)` where `i` is bounded by one field and the vector by another, so the exception escapes an executor that catches only `RCLError`.
- A cache or map keyed by an attacker-supplied id with no cap.
- `step * height` or `width * height * step` arithmetic without a buffer-length precondition.

## 2. Build the proof

Prefer the real package over a copied loop. Build it with ASan through colcon, then drive it with the upstream gtest fixture: add a test case, add `FRIEND_TEST` only when a private member must be set, and exercise both the direct path (set the command buffer) and the topic path (publish, spin the node, call `update()`). The second path is what proves the subscription callback is reachable; the first alone is a class-internal claim.

A standalone harness with the real message type is acceptable only when the package cannot be built; label it as a model of the function, not the class.

Exact CMake, colcon and test-injection snippets: `references/harness-recipes.md`.

## 3. Report it

- One issue per root cause. English title and body, exact commit, ASan log, reproduction steps, one-block fix suggestion.
- Re-check every quoted line against `raw.githubusercontent.com` at the named commit before posting; the local tarball can predate HEAD.
- The operator posts; you produce the final text plus a bundle of logs and test patches. Indonesian summary for the operator, no em-dashes.
- A DoS-only finding is still reportable, but grade it as DoS and never dress it as memory corruption.

## Pitfalls

- ASan cannot see reads made inside `librclcpp`: `rclcpp::Time::operator-` is uninstrumented, so an out-of-bounds `Rate::prev` read returns early with a caught exception. A forced store at the same address proves the index is outside the allocation, not that the natural path writes. State that distinction in the report.
- `rclcpp::Time` throws on `sec < 0`. Any `message_filters` node that converts a header stamp dies on one message; the executor catches only `rclcpp::exceptions::RCLError`. Reproduce end-to-end with a local publisher, two subscriptions and a synchronizer.
- `message_filters` rolling uses `.hpp` headers and C++20 concepts; `Subscriber` requires a QoS argument; building outside the package needs `src/message_event.cpp` and `src/connection.cpp` linked too.
- `gpio_controllers` trusts `interface_groups.size()` as the loop bound while indexing `interface_values`; the command callback stores the message verbatim. The upstream fixture is enough to prove the crash without a running `controller_manager`.
- `ros2_control` source builds need `ros2_control_cmake`; a fresh distro install does not include it.
- WSL execution: inline `$var` inside the `wsl.exe ... bash -lc "..."` string is stripped, and a heredoc inside a piped script silently fails to create files. Write the script to the Windows scratch dir, then run `tr -d '\r' < file | bash -s` and keep all variables inside the script.
- `cast logs` caps at about 10k matches per query, so chunk block ranges and read an exceeds-limit error as "shrink the window". Indexed address topics are 32-byte padded: slice the last 40 hex chars before passing one to `cast call` as an address.
- A public Arbitrum RPC serves head state only; historical calls fail with `missing trie node`. Fork at head when the target object still exists there.

## What this lane does not buy

ROS 2 and `ros2_control` have no paid bounty. Treat these findings as upstream engineering reports and reputation, not income. Do not let this lane consume time budgeted for paid targets.
