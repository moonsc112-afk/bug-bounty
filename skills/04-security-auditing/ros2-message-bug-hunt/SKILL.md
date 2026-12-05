---
name: ros2-message-bug-hunt
description: "Use when auditing ROS 2 packages for message-driven bugs."
version: 1.2.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [security, ros2, cpp, asan, memory-safety]
    related_skills: [finding-validation-gate, redteam-mindset, report-writing]
---

# ROS 2 message bug hunt

## When to use

Auditing ROS 2 packages (nav2, ros2_control, message_filters, image_transport, tf2, driver stacks) for bugs reachable from a topic or service message: out-of-bounds indexing, message-derived sizes, unbounded caches, uncaught exceptions. Also use when a sweep of several packages must produce a ranked candidate list rather than one-off leads. Use it as well for adjacent open-source robot software (PX4, ArduPilot) when the finding is a message- or file-driven memory-safety bug and the reporting channel is the open question.

Gate first, always: latest default branch, dedup upstream, then PoC. Most leads an ad-hoc sweep produces are already fixed on main, and a consumer that missed the fix is a backport request, not a novel advisory.

## 0. Coverage check when choosing targets

1. Parse REP-2005 for the package groups. It is the curated list of common ROS 2 packages, not the whole ecosystem.
2. Filter the ZDI published advisory table by vendor and product. The table is server-rendered; DOM-filter its rows rather than relying on the search page.
3. Query each candidate repo's GitHub security advisories (`gh api repos/OWNER/REPO/security-advisories`).
4. Rank by default-reachable message surface and prior advisory density, not stars. Absence of an advisory is not novelty, only absence of publication.
5. Prefer recently added transport, codec, and driver plugins over core packages: less review, no advisory history, and a smaller dedup surface. The absence of an advisory still has to be verified, not assumed.

## 1. Sweep a package

1. Fetch the default branch, never a tag: `https://codeload.github.com/<org>/<repo>/tar.gz/refs/heads/<branch>`. Branch names vary (`ros2`, `master`, `rolling`); read it from the repo API. Record the HEAD commit with the GitHub commits API for the report.
2. Enumerate every `create_subscription<T>` and keep the array-bearing types: `JointState`, `JointTrajectory`, `TFMessage`, `PointCloud2`, `Image`/`CompressedImage`, `DynamicInterfaceGroupValues`, `DiagnosticArray`.
3. For each callback check four things: is the array length validated; is an index from one array used on another; is a container resized or allocated from a message field; does the loop bound come from a different array than the one indexed.
4. Quote `file:line` from the downloaded source for every candidate. Drop anything you cannot quote. Zero candidates is a valid, useful result.
5. Dedup before calling anything new: GitHub issues/PR search on the symbol and on the message type (code search needs auth). Read the package's test tree too: a test that asserts the failure is intended behaviour and kills the report.

Known shapes that keep paying:

- `for (i < a.size()) b[i]` with no `a.size() == b.size()` check.
- `.at(i)` where `i` is bounded by one field and the vector by another, so the exception escapes an executor that catches only `RCLError`.
- A cache or map keyed by an attacker-supplied id with no cap. `tf2::BufferCore` is the concrete case: every new `frame_id` is inserted into `frames_`, `frameIDs_`, and `frameIDs_reverse_` with no limit or length check. A `/tf` `TFMessage` with unique 4 KB `child_frame_id` values grew a stock `tf2_monitor` by 423 MB in 12 s, about 8.5 KB per frame.
- `step * height` or `width * height * step` arithmetic without a buffer-length precondition.
- A `CompressedImage` transport that reads a fixed metadata header from `data` before checking `data.size()`, or feeds the payload into a decompressor with no output cap. Transport plugins subscribe to `<base>/<transport>` and load only when the subscriber forces that transport name.
- A `compressed_depth` RVL decoder that reads `cols`/`rows` with `memcpy` from the payload after only checking `data.size() > sizeof(ConfigHeader)`. That check guarantees as little as one payload byte; the first 8-byte read is out of bounds. Confirmed identically on Jazzy 4.0.7, Kilted 5.1.3, and rolling 7.0.1 at `codec.cpp:117`; rolling uses `create_subscription`, not `TransportHints`.
- Image transports can hide DoS in third-party decoders: `compressed_image_transport` calls `cv::imdecode` with no plugin-level output cap, and `theora_image_transport` does `&msg.data[0]` on a possibly empty vector. Prototype before reporting; neither is a clean RCE path.

## 2. Build the proof

Prefer the real package over a copied loop. Build it with ASan through colcon, then drive it with the upstream gtest fixture: add a test case, add `FRIEND_TEST` only when a private member must be set, and exercise both the direct path (set the command buffer) and the topic path (publish, spin the node, call `update()`). The second path is what proves the subscription callback is reachable; the first alone is a class-internal claim.

A standalone harness with the real message type is acceptable only when the package cannot be built; label it as a model of the function, not the class.

For a plugin transport, force the transport name with `TransportHints(node.get(), "<name>")`, pass it to `subscribe` by pointer, and preload the sanitizer for the dlopen'ed plugin. Recipe in `references/harness-recipes.md`.

Exact CMake, colcon and test-injection snippets: `references/harness-recipes.md`.

For DDS/CDR parser fuzzing, coverage build and RCE-vs-DoS triage: `references/fastdds-fuzzing.md`.

## 3. Report it

- One issue per root cause. English title and body, exact commit, ASan log, reproduction steps, one-block fix suggestion.
- Re-check every quoted line against `raw.githubusercontent.com` at the named commit before posting; the local tarball can predate HEAD.
- The operator posts; you produce the final text plus a bundle of logs and test patches. Indonesian summary for the operator, no em-dashes.
- A DoS-only finding is still reportable, but grade it as DoS and never dress it as memory corruption.
- Channel choice: private ZDI submission first when the finding could be sold; GitHub private advisory only as fallback. A public issue or PR kills ZDI eligibility, and an already-public finding is a reputation or upstream-fix item, not a paid lead.
- Read the project's AI-assisted disclosure policy before choosing the channel. PX4 requires AI-assisted findings to be filed as a public pull request with a fix, not a private advisory; ArduPilot requires a public issue with explicit AI/fuzzer disclosure. Either public step makes the finding ineligible for ZDI, so decide ZDI vs upstream before you file. Program table and channel decision: `references/robot-software-programs.md`.
- Submission gates, bundle contents and ZDI timeline: `references/zdi-submission.md`.

## Pitfalls

- ASan cannot see reads made inside `librclcpp`: `rclcpp::Time::operator-` is uninstrumented, so an out-of-bounds `Rate::prev` read returns early with a caught exception. A forced store at the same address proves the index is outside the allocation, not that the natural path writes. State that distinction in the report.
- `rclcpp::Time` throws on `sec < 0`. Any `message_filters` node that converts a header stamp dies on one message; the executor catches only `rclcpp::exceptions::RCLError`. Reproduce end-to-end with a local publisher, two subscriptions and a synchronizer.
- `message_filters` rolling uses `.hpp` headers and C++20 concepts; `Subscriber` requires a QoS argument; building outside the package needs `src/message_event.cpp` and `src/connection.cpp` linked too.
- `tf2::BufferCore::lookupOrInsertFrameNumber` never evicts frame IDs. A `/tf` flood with unique long `child_frame_id` values grows RSS by about 380 bytes per frame with short IDs, and about 8.5 KB per frame with 4 KB IDs. Reproduce with stock `tf2_monitor` plus an rclpy publisher; repeating one frame ID is the negative control.
- `image_transport::TransportHints` is passed to `subscribe` by pointer (`&hints`). Passing the object picks the templated overload and fails on the callback type. The default transport is `raw`, so without the explicit name the plugin never loads and the PoC tests nothing.
- A plugin loaded by `pluginlib` needs the ASan runtime preloaded (`LD_PRELOAD=$(g++ -print-file-name=libasan.so)`); linking the victim is not enough. Use the compiler that built the plugin: `gcc` can resolve to an older GCC libasan path that does not exist in the container, and the loader silently ignores the failed preload. Keep the rclpy attacker in a separate shell without the preload.
- The package name can lie about the codec: `zstd_image_transport` calls `zlib::Decomp`, not zstd. Audit the `zlib_cpp` path in the same package.
- `compressed_depth_image_transport` has a second payload parser: `decodeCompressedDepthImage` checks `message.data.size() > sizeof(ConfigHeader)` (12 bytes), then the RVL path reads `cols` and `rows` with two 4-byte `memcpy` calls. A 13-byte message (12-byte header plus one byte) trips ASan at `codec.cpp:117`. An earlier RVL input-check change added zero-dimension and pixel-ratio checks after that read, not an `imageData.size() >= 8` guard; both the 32-bit and 16-bit branches still read first.
- A generated DDS builtin deserializer can be a known dependency bug, not a new finding. `TypeLookup_Reply` over a 4-byte CDR header triggers an OOB read in `GUID_t` because `Cdr::read_encapsulation` subtracts attacker-controlled option alignment from `end_`; the same underflow is publicly reported upstream and is ZDI-ineligible. Dedup Fast-CDR issues before reporting any crash from this path, and do not relabel one call site as a new bug class.
- eProsima reporting: use the private Fast-DDS GitHub advisory form at `https://github.com/eProsima/Fast-DDS/security/advisories/new`; fallback is `support@eprosima.com` with the PGP key in `eProsima/policies` (fingerprint `47C9 326F B336 F759 7EB4 809E AF88 37E2 B6A8 41B6`). A reader-level TypeLookup crash without a packet-level victim is an upstream Fast-CDR parser report, not a ZDI submission.
- Fast-DDS manual writer/reader network PoC: same-process participants can deliver locally without UDP. Separate processes may bind `54001` while the writer still sends to `47100`, so capture both `lo` and `eth0` and verify the destination port before claiming network delivery.
- XCDRv2 direct member-header fuzzing saturates at `cov: 4`; a typed TypeLookup XCDRv2 harness reached `cov: 8` and 5.7M runs with no crash. Treat that as absence of a crash, not proof the path is safe.
- libFuzzer `-jobs=N` parent `Done N runs` is one worker's count, not the campaign total. Sum the per-worker `Done` lines and report the per-worker range plus total; a single parent number understates the run.
- Before listing a distro as affected, fetch that branch's source and confirm the vulnerable file or branch exists. A missing codec file means the path is absent, not that it was merely untested.
- A decompression-bomb PoC needs a release build and a valid 17-byte metadata header: the subscriber's pre-decompression `memcpy` from `&data[17]` is itself 17 bytes out of bounds, so an ASan build reports the OOB read first and never reaches `inflate`. Keep the OOB and the bomb as separate cases.
- RSS from one decompression callback returns to baseline; a post-run `VmRSS` check shows nothing even after a 256 MB expansion. Run the victim under `systemd-run` with `MemoryMax=512M` and `MemorySwapMax=0`, publish one large message, and assert `Result: oom-kill`. A 260,939-byte compressed payload was enough.
- Rolling's `image_transport` 7.x API differs: construct with `ImageTransport(*node)` and subscribe with `image_transport::create_subscription(*node, topic, cb, "zstd", rclcpp::QoS(10))`; `TransportHints` with a node pointer does not compile against the new `NodeInterfaces` signature. Jazzy and Kilted still use `TransportHints(node.get(), "zstd")` plus `&hints`.
- Rolling enables `_GLIBCXX_ASSERTIONS`: the OOB index aborts with `std::vector::operator[] __n < size()` before ASan reports. Run under `gdb -batch -ex run -ex bt` and take the `zstd_subscriber.cpp` frame; lack of an ASan report is not absence of the bug.
- `systemd-run` starts with no `HOME`; rclcpp aborts with `rcutils_expand_user failed` until `HOME`, `USER`, `ROS_HOME`, and `ROS_LOG_DIR` are passed. Do not `pkill -f '<binary path>'` from a shell whose command line contains that path; use `pkill -x <binary>` or a script file.
- `gpio_controllers` trusts `interface_groups.size()` as the loop bound while indexing `interface_values`; the command callback stores the message verbatim. The upstream fixture is enough to prove the crash without a running `controller_manager`.
- `ros2_control` source builds need `ros2_control_cmake`; a fresh distro install does not include it.
- WSL execution: inline `$var` inside the `wsl.exe ... bash -lc "..."` string is stripped, and a heredoc inside a piped script silently fails to create files. Write the script to the Windows scratch dir, then run `tr -d '\r' < file | bash -s` and keep all variables inside the script.
- WSL ROS scripts: do not use `set -u`. `source /opt/ros/jazzy/setup.bash` reads unset `AMENT_*` variables and aborts. Use `set -eo pipefail`. A small C++ harness linked against installed `libtf2` also needs `LD_LIBRARY_PATH=/opt/ros/jazzy/lib` at runtime; `-rpath` does not cover `libtf2`'s transitive `librcutils`.
- `cast logs` caps at about 10k matches per query, so chunk block ranges and read an exceeds-limit error as "shrink the window". Indexed address topics are 32-byte padded: slice the last 40 hex chars before passing one to `cast call` as an address.
- A public Arbitrum RPC serves head state only; historical calls fail with `missing trie node`. Fork at head when the target object still exists there.

## What this lane does buy

No vendor bounty, but ZDI is a real paid channel. It has acquired and published Open Robotics ROS 2 advisories covering both RCE and denial of service, including RViz out-of-bounds DoS at CVSS 6.5 and an sros2 XXE, and disclosed them as 0-days when the vendor did not respond. ZDI accepts ROS 2 DoS, not only RCE, but DoS acceptance is rare and lower priority than RCE; expect a backport-gap finding to be declined.

Report privately to ZDI before any GitHub issue, PR, Discourse thread, or blog post; a public writeup makes the bug ineligible. Payout has no public rate card, so treat it as low-probability upside, not baseline income. Do not let this lane consume time budgeted for paid smart-contract targets.
