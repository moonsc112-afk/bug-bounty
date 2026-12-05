---
name: robotics-software-fuzzing
description: "Use when fuzzing ROS 2, DDS/RTPS, RViz, or robot firmware."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, windows]
metadata:
  hermes:
    tags: [Robotics, ROS2, DDS, RTPS, Fuzzing, BugBounty]
    related_skills: [bug-bounty-harness-engineering, bugbounty-target-selection]
---

# Robotics software fuzzing

## When to use

Hunting bugs in robot software: ROS 2, RViz, DDS/RTPS middleware, PX4 and
ArduPilot, robot vendor firmware, or robot companion apps. Also use when
building a fuzzing lab for these targets, proving data-path reachability, or
deciding between a coordinated disclosure route and a vendor bounty.

This skill is the technical lab layer. For platform selection and payout
screening use `bugbounty-target-selection`; for the general harness pipeline use
`bug-bounty-harness-engineering`.

## Non-negotiables

1. **Start with a parser, not a robot.** RViz mesh and point-cloud loaders,
   `sros2` policy XML, and Fast DDS RTPS packets are reproducible without
   hardware and have ZDI precedent. Ask at engagement start whether the
   operator owns or can borrow the device, before building any device kit. If
   the answer is no, stop at emulation plus a vendor internal-reproduction
   request: do not write a device runbook or promise a submission. Vendor
   programs such as USRC reject static or emulation-only evidence, so hardware
   access is a target-selection gate.
2. **Match compiler, ASan runtime, and dependency ABI.** A clang
   libFuzzer binary linked against a g++ ASan library aborts with
   `Your application is linked against incompatible ASan runtimes`. Rebuild one
   side, or use the same compiler for both. Also link the exact Fast-CDR version
   the Fast-DDS install was built against; mixing a newer Fast-CDR into an older
   Fast-DDS produces layout and ABI false positives that look like OOB bugs.
3. **Choose the report route before touching upstream.** Open Robotics, PX4,
   and ArduPilot run public or private VDPs with no cash. If the bug is
   high-impact and unpatched, ZDI first. A public issue or a vendor submission
   burns the ZDI option because ZDI refuses already-reported bugs.
4. **Separate memory corruption from resource exhaustion and parser aborts.**
   OOM, assertion, and hang artifacts are evidence, not ZDI findings. An ASan
   read crash in a deserializer is memory safety, but it is not automatically a
   release DoS: replay the same packet against a no-ASan release build before
   claiming remote impact. A 2-byte OOB read usually lands in live heap and
   continues (`udp_no_crash`), so only a release crash, a write/UAF, or a proven
   info leak supports a ZDI or network-DoS claim. Cap `sampleSize`,
   `fragmentSize`, `fragmentsInSubmessage`, and `fragmentStartingNum` in the
   fuzzer so OOM does not stop the memory-safety campaign.
5. **Prove reachability with a real reader.** A parser-only harness is not
   enough. Build a real `StatefulReader`, feed a real RTPS DATA_FRAG wire
   message, check the reader history, then repeat over UDP with an enabled
   participant. For built-in services such as TypeLookup, call the manager's
   receive method with a `CacheChange_t` first; that is the exact listener path.
   Managers often expose it as protected, so use a derived test accessor. For an
   inbound built-in reader, add a writer proxy and feed the real
   `MessageReceiver`; in-process parsing is not UDP transport.
   If a built-in writer reports matched endpoints and `add_change` success but no
   DATA appears on the wire, isolate transport with the manual writer/reader
   template; it proves the writer and reader path before you chase discovery.
   See `references/fastdds-rtps-fuzzing.md`,
   `references/fastdds-cdr-deserializer-pocs.md`, and
   `templates/manual_stateful_writer_reader.cpp`.
6. **Vendor firmware is mostly VDP.** Unitree, iRobot, Yarbo, and DJI pay
   meaningful cash. AgiBot, Boston Dynamics, Universal Robots, UBTech, ABB,
   FANUC, Roborock, Ecovacs, and Dreame run VDPs with no or unclear cash.
   Hardware testing needs written authorization; never test an operating robot.
   On a bashrunner-exposed robot, send only a read-only probe such as
   `get_ip_address.sh`; never calibration or motor scripts.
7. **Report in the user's style.** Casual Indonesian, no em-dashes, results
   first, files via `MEDIA:` links, end with a short numbered option list.
   Account, KYC, and submission steps belong to the operator.
8. **Offload the heavy build when RAM is tight.** RViz ASan source builds and
   Fast DDS ASan builds are CPU and memory heavy. On a 6GB WSL box use
   `CMAKE_BUILD_PARALLEL_LEVEL=2`; below that, use the Docker sandbox or
   Simular Box. Keep harnesses, seeds, and artifacts in the engagement folder.

## Procedure

1. **Pick the target and route.** Check whether the bug is in an open-source
   parser, a vendor firmware image, or a paid hardware program. Confirm the
   program is live. Use `references/report-routes.md` for the ZDI, Pwn2Own, and
   robot-vendor decision table.
2. **Build the smallest lab that reaches the bug.** Prefer a unit or integration
   harness over a full application build. For RViz use the mesh loader; for
   Fast DDS use the RTPS parser and fragment reassembly. See the two topical
   references.
3. **Reproduce a known-good path first.** Smoke test with a benign seed before
   fuzzing. For RViz the output is `mesh=<ptr> invalid=0`; for Fast DDS the
   reachability harness prints `REACHABLE` and `REACHABLE_UDP`. For a vendor
   DDS service, dry-run and mock the request layer locally before the first
   live probe; hardware is not the first execution of the script.
4. **Fuzz with seeds that carry the target structure.** RTPS DATA_FRAG layouts
   and mesh files are structured; a random seed spends its budget on rejection.
   Start from one valid packet or mesh, then mutate.
5. **Triage by mechanism.** Read the ASan trace, minimize, reproduce in a CLI,
   and classify: heap/OOB/use-after-free versus OOM, assertion, or parser
   rejection. For a UDP OOM, first check that the artifact contains a DATA_FRAG;
   a HEARTBEAT or empty artifact is misattributed, so reproduce in the stateful
   or synchronous harness before calling it a product bug. Only the first class
   is worth a ZDI report.
6. **Verify reachability before claiming impact.** For Fast DDS, wire-level and
   UDP harnesses prove parser, reader, and reassembly. For RViz, the loader
   path is local; a Marker or PointCloud message is the remote-adjacent path.
7. **Route the report.** ZDI for high-impact unpatched bugs; eProsima GitHub
   Security Advisories for Fast DDS; Open Robotics VDP for ROS 2 common
   packages; the vendor VDP or bounty for firmware. DoS goes to a robustness
   note, not ZDI.

## Pitfalls

- **ROS 2 Jazzy and RViz rolling have different mesh APIs.** Jazzy exposes
  `loadMeshFromResource(path)`; rolling exposes
  `loadMeshFromMemory(name, filename, data, previous, invalid)`. Keep a compile
  switch; do not hardcode one API.
- **Ogre plugin libraries have no `lib` prefix.** Linking `${OGRE_LIBRARIES}`
  produces `cannot find -lPlugin_BSPSceneManager` and similar. Link `OgreMain`
  only and load plugins at runtime through `OGRE_PLUGIN_PATH`.
- **Create the `rviz_rendering` resource group before loading a mesh.** Ogre
  throws `ItemIdentityException: Cannot find a group named rviz_rendering`
  otherwise.
- **`LD_LIBRARY_PATH` must include the overlay, `/opt/ros/jazzy/lib`, and the
  Ogre vendor libraries** when running a source-built ASan RViz. Missing
  `libOgreOverlay` or `libresource_retriever` is a path problem, not a build
  failure.
- **Fast DDS needs `foonathan_memory_DIR` pointed at
  `.../lib/foonathan_memory/cmake`.** `CMAKE_PREFIX_PATH` alone does not find
  that layout.
- **Define `FUZZING_BUILD_MODE_UNSAFE_FOR_PRODUCTION` for both the library and
  `MessageReceiver` harness.** Without it a `MessageReceiver(NULL, ...)` crashes
  on the security path, and the harness and library have different class
  layouts.
- **Do not put `-fsanitize=fuzzer` in global `CMAKE_EXE_LINKER_FLAGS`.** The
  compiler check then links libFuzzer into a test program and fails with a
  duplicate `main`. Add libFuzzer only to fuzzer targets through
  `LIB_FUZZING_ENGINE`.
- **`CacheChange_t::setFragmentSize(create_fragment_list=true)` needs a buffer
  sized by `calculate_required_fragmented_payload_size`.** Allocating only
  `payload_size` produces a false heap overflow inside `setFragmentSize`, not a
  Fast DDS bug.
- **A UDP participant must be created with `enabled=true`.** With `false` the
  receiver thread is not listening and `reader_history` stays zero. Pin
  `defaultUnicastLocatorList` to a known loopback port for the test.
- **Check the UDP bind while the reader is still alive.** Run the reader and
  `ss -lunp | grep <port>` in the same script; a check after the process exits
  reports no listener even when the socket bound correctly, which sends the
  investigation toward transport configuration instead of test timing.
- **The real `addMessageDataFrag` wire packet is not a bare DATA_FRAG at offset
  20.** The 72-byte packet has INFO_TS (`0x09`) at offset 20 and DATA_FRAG
  (`0x16`) at offset 32. Dump it from `datafrag_udp_reachability`, walk the
  submessage chain, and patch and cap every DATA_FRAG. A fixed-offset patcher
  leaves the real submessage addressed to readerId 0 and the reader history
  stays zero. A mutated INFO_TS id can also look like `0x16`, so never trust
  the first matching byte.
- **Give the UDP fuzzer an `atexit` teardown and reject multi-RTPS inputs.**
  Without teardown, ASan can report a receiver-thread
  `heap-use-after-free` after libFuzzer prints `Done`; that is a process-exit
  race, not a finding. Without the single-message and size cap, malformed
  multi-message packets produce OOM/DoS artifacts instead of memory-safety
  coverage. Reject submessage `length == 0` and `INFO_TS` length other than 8;
  both let the parser reach a DATA_FRAG that the walker never caps.
- **Network-fuzzer artifacts can be misattributed.** The receiver thread is
  asynchronous; when OOM fires there, libFuzzer may save the input the main
  thread is currently sending. If the artifact has no DATA_FRAG (a HEARTBEAT or
  empty file), do not use it as an exact PoC. Reproduce with the in-process
  stateful harness or the synchronous replay harness, and keep the two harnesses
  on different loopback ports.
- **Clear reader history against payload size, not just change count.** A
  1024-change history with 1 MB payloads accumulates over 1 GB and produces an
  empty OOM artifact after millions of runs. Clear above 64 changes every 256
  sends; rising RSS with no single bad packet is harness accumulation, not a
  product finding.
- **Huge `sampleSize` or geometry is remote resource exhaustion.** It matches
  the Fast DDS DATA_FRAG DoS class. Cap it in the fuzzer, save the OOM artifact,
  and do not present it as memory corruption.
- **Matched endpoints and `add_change` success do not prove delivery.** Count
  `reader_matched` and `writer_matched`, but confirm `getHistorySize()` on the
  reader or capture the actual UDP packet. A history of zero means the
  deserializer never ran, even when the writer accepted the change.
- **Do not fuzz through a known public bug.** Patch the public defect in a
  matched-version build to reach adjacent code, then verify the original crash
  is gone. Never resubmit the patched public issue as a new finding.
- **Fork mode is for discovery, not proof.** `-ignore_crashes=1` is honored only
  with `-fork`; a non-fork run still aborts on the first known crash. Replay
  every fork artifact through a non-fork harness and group by ASan summary.
  Hundreds of artifacts with the same summary are one bug, not coverage.
- **Built-in manager `receive` methods are often protected.** Derive a test
  subclass with `using TypeLookupManager::receive`; do not instantiate
  `TypeLookupRequestListener` with an uninitialized manager, because its
  constructor starts a thread with default settings and aborts in
  `create_thread`.
- **RTPS DATA to a built-in reader needs the victim prefix and a matched writer
  proxy.** `MessageReceiver` drops DATA whose destination prefix is not the
  participant prefix, and `StatefulReader::process_data_msg` drops data from an
  unmatched writer. Add a `WriterProxyData`, call `matched_writer_add_edp`, and
  use the victim participant's GUID prefix in the RTPS header.
- **A generated-message fuzzer needs a selector byte outside the CDR payload.** The CDR header begins with `0x00`, so using `data[0] % N` for type selection always picks type 0. Prepend a selector byte, deserialize from `data + 1`, and reject nonzero encapsulation option bytes (`payload[2]`, `payload[3]`) to skip the known option-padding OOB read.
- **TypeLookup Request and Reply seeds are not interchangeable.** The default
  request union is invalid; set `getTypes(TypeLookup_getTypes_In())` before
  `serialize`, and keep separate Request and Reply corpora.
- **Assimp assertion failures and PLY parser hangs are DoS, not memory
  corruption.** The DAE loader can abort inside Assimp, and a PLY input can spin
  without producing an artifact. Use a per-input timeout and keep both out of
  ZDI.
- **A secondary-dev package is not firmware.** Search community code for the full `package_<version>_<model>_<epoch>.upk` basename and fetch it from the OSS CDN; the vendor download page often omits it. Read the root `package.json` before comparing builds. See `references/unitree-firmware-audit.md`.

## Support files

- RViz mesh loader lab: `references/rviz-mesh-fuzzing.md`
- Fast DDS and RTPS lab: `references/fastdds-rtps-fuzzing.md`
- Fast-CDR deserializer and TypeLookup PoC: `references/fastdds-cdr-deserializer-pocs.md`
- MCAP and rosbag2 parser lab: `references/mcap-fuzzing.md`
- ROS 2 generated-message deserialization fuzzing: `references/ros2-generated-types-fuzzing.md`
- Manual writer/reader transport template: `templates/manual_stateful_writer_reader.cpp`
- ZDI, Pwn2Own, and robot vendor routes: `references/report-routes.md`
- Unitree UPK acquisition, extraction, static audit, emulation, no-device vendor disclosure, and device DDS probes: `references/unitree-firmware-audit.md`
- Generic Unitree DDS request runner: `templates/unitree_dds_request.py`
