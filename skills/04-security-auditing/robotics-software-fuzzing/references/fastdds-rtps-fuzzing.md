# Fast DDS and RTPS fuzzing

Target: eProsima Fast DDS, the default RMW for ROS 2 Humble/Iron/Jazzy and a
component of Autoware. The interesting surface is the RTPS wire parser and the
DATA_FRAG reassembly path.

## 1. Build

Use clang, ASan, and `FUZZING_BUILD_MODE_UNSAFE_FOR_PRODUCTION` for the library.
The define is mandatory: `MessageReceiver(NULL, ...)` does not have a participant
and crashes or changes layout without it.

```bash
ROOT=$PWD
INSTALL=$ROOT/install
SAN="-fsanitize=address -fno-omit-frame-pointer -g -O1"
FUZZ_DEF="-DFUZZING_BUILD_MODE_UNSAFE_FOR_PRODUCTION"

cmake -S foonathan_memory_vendor -B build-fm \
  -DCMAKE_INSTALL_PREFIX=$INSTALL -DBUILD_SHARED_LIBS=OFF \
  -DBUILD_MEMORY_TOOLS=OFF -DBUILD_MEMORY_EXAMPLES=OFF \
  -DBUILD_MEMORY_TESTS=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build build-fm -j4
cmake --install build-fm

cmake -S fastcdr -B build-cdr -DCMAKE_INSTALL_PREFIX=$INSTALL \
  -DCMAKE_PREFIX_PATH=$INSTALL -DBUILD_SHARED_LIBS=OFF \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_C_COMPILER=clang \
  -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_FLAGS="$SAN" \
  -DCMAKE_CXX_FLAGS="$SAN" -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=address"
cmake --build build-cdr -j4
cmake --install build-cdr

cmake -S Fast-DDS -B build-dds -DCMAKE_INSTALL_PREFIX=$INSTALL \
  -DCMAKE_PREFIX_PATH=$INSTALL \
  -Dfoonathan_memory_DIR=$INSTALL/lib/foonathan_memory/cmake \
  -DBUILD_SHARED_LIBS=OFF -DBUILD_TESTING=OFF -DCOMPILE_EXAMPLES=OFF \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_C_COMPILER=clang \
  -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_FLAGS="$FUZZ_DEF $SAN" \
  -DCMAKE_CXX_FLAGS="$FUZZ_DEF $SAN" \
  -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=address"
cmake --build build-dds -j4
cmake --install build-dds
```

`foonathan_memory_DIR` must point at `.../lib/foonathan_memory/cmake`.
`CMAKE_PREFIX_PATH` alone does not find that layout.

## 2. Fuzzer targets

Seven harnesses, each with a different job:

| Harness | Input | What it proves |
|---|---|---|
| `fuzz_processCDRMsg` | Full RTPS packet, 20-64000 bytes | RTPS submessage parser |
| `fuzz_add_fragments` | 12-byte geometry + payload | `CacheChange_t::add_fragments` |
| `datafrag_reachability` | One constructed DATA_FRAG | Wire bytes reach a real `StatefulReader` |
| `datafrag_udp_reachability` | One constructed DATA_FRAG over UDP | Transport, receiver, reader, reassembly |
| `fuzz_datafrag_udp` | Mutated full RTPS packet over UDP | Real participant receiver and reader under mutation |
| `fuzz_datafrag_udp_sync` | One packet, wait for reader history | Synchronous attribution for OOM/crash replay |
| `fuzz_data_udp` | Mutated full RTPS packet with DATA or DATA_FRAG | DATA/state-machine path with a real reader |

The upstream `fuzz_processCDRMsg` uses `MessageReceiver(NULL, ...)`, so it has no
associated readers and DATA/DATA_FRAG may be dropped before the reader. Use it for
parser coverage, not as proof that the reader path runs.

Build the fuzzers with libFuzzer added only at the fuzzer target:

```bash
LIB_FUZZING_ENGINE="-fsanitize=fuzzer" \
cmake -S . -B build -DFASTDDS_SOURCE_DIR=$ROOT/Fast-DDS \
  -DCMAKE_PREFIX_PATH=$INSTALL \
  -Dfoonathan_memory_DIR=$INSTALL/lib/foonathan_memory/cmake \
  -DCMAKE_CXX_COMPILER=clang++ \
  -DCMAKE_CXX_FLAGS="$FUZZ_DEF -fsanitize=fuzzer-no-link,address -g -O1" \
  -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=address"
cmake --build build -j2
```

Do not put `-fsanitize=fuzzer` in global `CMAKE_EXE_LINKER_FLAGS`. The CMake
compiler test links libFuzzer into a program with its own `main` and fails with a
duplicate `main` and an undefined `LLVMFuzzerTestOneInput`.

## 3. DATA_FRAG layout

RTPS header is 20 bytes: `RTPS`, version 2.3, vendor ID, 12-byte GUID prefix.
DATA_FRAG submessage ID is `0x16` in Fast DDS. The body is:

| Field | Size | Notes |
|---|---:|---|
| extraFlags | 2 | |
| octetsToInlineQos | 2 | 16 in this implementation |
| readerId | 4 | target reader entity ID |
| writerId | 4 | writer entity ID |
| writerSN | 8 | sequence number, must be positive |
| fragmentStartingNum | 4 | 1-based |
| fragmentsInSubmessage | 2 | nonzero |
| fragmentSize | 2 | nonzero |
| sampleSize | 4 | total serialized payload size |
| payload | n | fragments |

A seed generator makes a valid packet and varies `sampleSize`, `fragmentSize`,
`fragmentsInSubmessage`, and `fragmentStartingNum`.

## 4. Reachability

Parser-only fuzzing is not enough. `datafrag_reachability` creates a real
participant, a RELIABLE `StatefulReader`, a matching writer, and a real
`MessageReceiver`. It builds a DATA_FRAG wire message with
`RTPSMessageCreator::addMessageDataFrag`, feeds it to `processCDRMsg`, and checks
`reader_history.getHistorySize()`.

Expected output:

```text
wire_bytes=72 reader_history=1 fragment_size=4 payload=8
REACHABLE
```

For UDP, `datafrag_udp_reachability` creates the participant with
`enabled=true` and a fixed `defaultUnicastLocatorList` on `127.0.0.1:47100`,
builds the same DATA_FRAG message, and sends it with `sendto`.

Expected output:

```text
udp_bytes=72 reader_history=1 port=47100
REACHABLE_UDP
```

With `enabled=false` the receiver thread is not listening and the history stays
zero. That is the first thing to check when UDP reachability fails.

## 5. Integration fuzzer

`fuzz_datafrag_stateful` feeds full RTPS packets to a real `MessageReceiver` and
real `StatefulReader`. It canonicalizes the RTPS GUID prefix, readerId, writerId,
and writerSN so each packet is addressed to the local reader and gets a fresh
sequence number.

Before fuzzing, cap geometry or the fuzzer will stop on OOM before it can explore
memory-safety bugs:

| Field | Safe cap for fuzzing |
|---|---:|
| Input size | <= 512 bytes |
| fragmentStartingNum | <= 4096 |
| fragmentsInSubmessage | <= 16 |
| fragmentSize | 1 to 1024 |
| sampleSize | <= 64KB |

A huge `sampleSize` or wild geometry is remote resource exhaustion. Save the OOM
artifact as DoS evidence, but do not call it memory corruption and do not submit
it to ZDI. Fast DDS policy excludes DoS and resource exhaustion.

## 6. UDP network fuzzer

`fuzz_datafrag_udp` is the only harness that mutates packets and sends them over
UDP. It creates an enabled participant on `127.0.0.1:47100`, a RELIABLE
`StatefulReader`, a matching writer, and a connected UDP socket. Each input is
sent with `send()` to the participant, which dispatches it through
`MessageReceiver` to the real reader.

Best seed: the 72-byte packet dumped by `datafrag_udp_reachability` to
`/tmp/valid_datafrag.bin`. The `addMessageDataFrag` wire message is **not** a
bare DATA_FRAG at offset 20. Its submessage chain is:

| Offset | Submessage | Length |
|---:|---|---:|
| 20 | INFO_TS (`0x09`) | 8 |
| 32 | DATA_FRAG (`0x16`) | 36 |

A fixed-offset canonicalizer that patches bytes 28/32/36 patches INFO_TS fields
and leaves the real DATA_FRAG addressed to readerId 0. The reader silently
drops the packet and `reader_history` stays 0. Walk the submessage chain, find
every `0x16`, and patch readerId at `offset+8`, writerId at `offset+12`, and
writerSN at `offset+16`.

A mutated INFO_TS id can become `0x16`, so scan and cap every DATA_FRAG, not
just the first `0x16`. Reject inputs with more than one `RTPS` magic and cap the
input at 512 bytes; multi-message packets make the walker ambiguous and open a
separate OOM path. Reject submessage `length == 0` and `INFO_TS` length other
than 8 as well. A zero length or a one-byte INFO_TS lets the parser read a
DATA_FRAG that the walker never sees, and the later `reserve_cache` can request
gigabytes.

Diagnostic: after 100 sent packets, sleep 100 ms and print
`udp_fuzz_history=<size>`. A nonzero value proves the UDP path reached the
reader. A zero value means the seed layout or locator is wrong.

Baseline: `Done 426484 runs in 31 second(s)` with `udp_fuzz_history=12`, no
crash. Without geometry caps the network fuzzer finds OOM/DoS on malformed
multi-message packets; that is the same remote resource-exhaustion class, not a
ZDI finding.

Register an `atexit(teardown)` that removes the writer, reader, and participant
and closes the socket. Without it, ASan can report a `heap-use-after-free` in
the receiver thread **after** libFuzzer prints `Done`. That is a process-exit
race between the fuzzer teardown and the receiver thread, not a stable product
bug. Do not submit it without a standalone reproducer.

Keep reader history small: clear it when it exceeds 64 changes every 256 sends.
A 1024-change history with 1 MB payloads grows past 1 GB. The resulting OOM
artifact is empty and is harness accumulation, not a packet trigger. Tight caps
raise throughput and keep RSS stable in smoke, but they do not replace
submessage-length validation.

## 7. DATA and state-machine fuzzing

`fuzz_data_udp` is a sibling of `fuzz_datafrag_udp` that canonicalizes both DATA
(`0x15`) and DATA_FRAG (`0x16`). Apply fragment geometry caps only to `0x16`;
DATA has no fragment fields. A valid seed comes from
`RTPSMessageCreator::addMessageData`, not a hand-built DATA_FRAG with the ID
changed. The resulting 64-byte packet has INFO_TS at offset 20 and DATA at
offset 32, with the payload inline; the real reader history should become 1
(`udp_fuzz_history=1`).

When patching a DATA submessage, guard the sequence write at `offset + 24` as
well as the reader/writer IDs at `offset + 8`/`12`; a guard of `offset + 20` is
enough for the IDs but an 8-byte `writerSN` write runs past the buffer. This is a
harness OOB, not a product bug.

## 8. Synchronous replay and artifact attribution

The UDP fuzzer's receiver thread is asynchronous. When OOM or a crash fires
there, libFuzzer saves the input currently being sent by the main thread, which
may not be the trigger. An artifact with no DATA_FRAG, such as HEARTBEAT `0x12`
with length 0 or submessage `0x53` with length 21506, is misattributed; do not
submit it as an exact PoC.

`fuzz_datafrag_udp_sync` fixes attribution: send one packet, then wait until
`reader_history->getHistorySize()` changes or 200 ms expires. Create it on a
different loopback port from the async fuzzer (sync 47102, async 47100) so both
can run at once. `SYNC_VERBOSE=1` prints `sync_processed` and `history`;
`SYNC_NO_CAPS=1` disables caps for replaying old artifacts. The `ReaderListener`
callback is `on_new_cache_change_added` (snake_case); the processed counter may
stay 0 while history changes, so wait on both.

Replaying the saved corpus with caps disabled can be all clean. That means the
trigger was a transient mutation or a stateful sequence, not a saved file. Do
not claim an exact packet; use the in-process stateful artifacts for PoC and
describe the UDP artifact as misattributed.

## 9. Harness-specific pitfalls

- `CacheChange_t::setFragmentSize(create_fragment_list=true)` stores one index
  per fragment inside the payload buffer. Allocate with
  `calculate_required_fragmented_payload_size()`; allocating only `payload_size`
  produces a false heap overflow in the harness.
- `fuzz_add_fragments` must validate `payload_size`, `fragment_size`, `start`,
  and `count` before touching the library, or the harness finds its own OOM.
- The Fast DDS security policy only accepts remotely triggerable bugs in the
  network data path. A bug that needs the library API or host access is out of
  scope even if it is a real memory error.
- Report Fast DDS through GitHub Security Advisories. For ROS 2 integration
  bugs, coordinate with Open Robotics as well.
- Do not trust a hand-built DATA_FRAG seed for the UDP fuzzer. Dump the exact
  wire message from `RTPSMessageCreator::addMessageDataFrag`; the INFO_TS and
  submessage lengths are part of the valid layout.
- A UAF that appears only after libFuzzer's `Done` line is teardown, not a
  finding. Add `atexit` cleanup and reproduce in a standalone send-one-packet
  program before claiming impact.
- `ReaderListener::on_new_cache_change_added` is snake_case. The CamelCase
  spelling does not override the virtual method and fails to compile.
- If the sync harness history stays 0, check the loopback port. An async campaign
  on 47100 owns the port and the sync participant sends into the wrong process.
- An empty OOM artifact plus hundreds of live allocations is history
  accumulation, not a single packet. Clear reader history aggressively before
  calling it a product bug.
