# Fast-CDR deserializer and TypeLookup PoCs

Use this when the target is CDR message deserialization, not the RTPS packet
parser. Fast-DDS built-in services such as TypeLookup deserialize a
`SerializedPayload_t` through generated `TopicDataType` code, so an RTPS-only
harness does not reach them.

## Build with a matched dependency ABI

Build Fast-CDR from the exact version the Fast-DDS install expects, with the same
compiler and ASan runtime as the harness. A newer Fast-CDR linked into an older
Fast-DDS can change class layout and produce a false OOB.

```bash
cmake -S fastcdr -B build-cdr \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo -DBUILD_TESTING=OFF \
  -DCMAKE_CXX_COMPILER=clang++ \
  -DCMAKE_INSTALL_PREFIX=$ROOT/fastcdr-match \
  -DCMAKE_CXX_FLAGS="-fsanitize=address -fno-omit-frame-pointer" \
  -DCMAKE_SHARED_LINKER_FLAGS="-fsanitize=address"
cmake --build build-cdr -j8 --target install
```

Link the harness with `-L$ROOT/fastcdr-match/lib -lfastcdr` and put that directory
first in `LD_LIBRARY_PATH`. Confirm with `ldd` that `libfastcdr.so.2` resolves to
the matched build, not the ROS or system copy.

## Non-ASan release check

An ASan OOB read is not enough to claim a remote DoS. Build a second tree without
ASan, with shared libraries, and replay the same packet before writing a report.
Static Fast-CDR built without `-fPIC` cannot link into shared Fast DDS
(`relocation R_X86_64_TPOFF32 ... recompile with -fPIC`). Build Fast-CDR shared
and PIC, then point Fast DDS at it:

```bash
cmake -S fastcdr -B build-release \
  -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON \
  -DCMAKE_POSITION_INDEPENDENT_CODE=ON -DCMAKE_C_FLAGS="-fPIC -O2 -g" \
  -DCMAKE_CXX_FLAGS="-fPIC -O2 -g" \
  -DCMAKE_INSTALL_PREFIX=$ROOT/install-release
cmake --build build-release -j2 && cmake --install build-release

cmake -S Fast-DDS -B build-release -DBUILD_SHARED_LIBS=ON \
  -Dfastcdr_DIR=$ROOT/install-release/lib/cmake/fastcdr \
  -Dfoonathan_memory_DIR=$ROOT/install/lib/foonathan_memory/cmake \
  -DCMAKE_PREFIX_PATH="$ROOT/install-release;$ROOT/install" \
  -DCMAKE_INSTALL_PREFIX=$ROOT/install-release
cmake --build build-release -j2 --target fastdds && cmake --install build-release
```

Install may warn that `fast-discovery-server` is missing; the shared library is
still installed and usable. Build the UDP harness without ASan against the
release install. Internal symbols such as `MessageReceiver::processCDRMsg` and
`RTPSMessageCreator::addMessageData` are exported by the shared build. If the
release run prints `udp_no_crash`, the ASan finding is a latent OOB read, not a
reliable remote DoS. Downgrade the report accordingly.

## XCDRv2 seed and filter

Do not reuse the XCDRv1 seed when the goal is XCDRv2. Serialize with
`DataRepresentationId_t::XCDR2_DATA_REPRESENTATION`; the resulting 64-byte seed
starts with `00 07 00 00` (PLAIN_CDR2 little-endian), not `00 01 00 00`. Before
fuzzing, keep only XCDRv2 payloads and zero option bytes:

```cpp
if (size < 4 || (data[1] & 0xFEu) != 0x06u || data[2] != 0 || data[3] != 0) {
    return 0;
}
```

Run XCDRv2 in a separate corpus and artifact directory. A clean XCDRv1 session
says nothing about XCDRv2 map, union, sequence, or optional paths.

## Three levels of harness

| Level | Input | Proves |
|---|---|---|
| Type deserializer | `SerializedPayload_t` | Generated `TopicDataType::deserialize` alone |
| Service receive | `CacheChange_t` + payload | The manager receive method used by the real listener |
| UDP | Actual RTPS DATA | Transport, matching, and listener together |

Start at level 2 for built-in services. Level 3 is required only before claiming
network reachability. A level 2 crash in the manager receive method proves the
service path but not UDP transport; keep the claim separate.

### Level 1: generated type deserializer

```cpp
SerializedPayload_t payload(static_cast<uint32_t>(size));
std::memcpy(payload.data, data, size);
payload.length = static_cast<uint32_t>(size);

TypeLookup_Reply reply;
TypeLookup_ReplyPubSubType type;
type.deserialize(payload, &reply);
```

The payload must include the four-byte CDR encapsulation. Include the generated
`*CdrAux.ipp` through the generated `*PubSubTypes.cxx` if coverage is needed;
linking only a prebuilt `libfastdds` gives almost no counters because the
deserializer object lives inside the shared library.

### Level 2: manager receive

Construct a `CacheChange_t` with the payload and call the same method the RTPS
listener calls:

```cpp
eprosima::fastdds::rtps::CacheChange_t change;
change.serializedPayload.data = const_cast<octet*>(payload.data());
change.serializedPayload.length = payload.size();
change.serializedPayload.max_size = payload.size();

TypeLookup_Reply reply;
tlm->receive(change, reply);
```

This is the best evidence before UDP. It exercises
`prepare_receive_payload()` and the generated deserializer exactly as the
listener does.

### TypeLookup request specifics

`TypeLookupManager::receive` is protected. Expose it with a test subclass:

```cpp
struct TestTypeLookupManager : TypeLookupManager
{
    using TypeLookupManager::receive;
};
```

A valid request seed is not the default-constructed type. Set the union member
before serializing or the serializer throws `BadParamException`:

```cpp
TypeLookup_Request request;
request.header().instanceName() = "fuzz";
request.data().getTypes(TypeLookup_getTypes_In());
TypeLookup_RequestPubSubType type;
SerializedPayload_t payload(8192);
type.serialize(&request, payload,
        eprosima::fastdds::dds::DataRepresentationId_t::XCDR_DATA_REPRESENTATION);
```

Use accessors (`header()`, `data()`), not data members. Deserialize Request and
Reply with separate corpora; a Request payload is not a valid Reply payload.

### Reply seed and fork fuzzing

A valid Reply seed needs the union member set before serialization:

```cpp
TypeLookup_Reply reply;
reply.return_value().getType(TypeLookup_getTypes_Result());
```

Use a separate `fuzz_typelookup_reply` target. The Reply path reaches
`TypeLookup_getTypes_Out` and finds the same `Cdr::deserialize(short&)` defect
through a different generated type; do not assume a Request PoC covers Reply.

When a known read crash stops every campaign, run libFuzzer in fork mode:

```bash
./fuzz_typelookup_reply -fork=4 -ignore_crashes=1 \
  -max_total_time=600 -rss_limit_mb=2048 \
  -artifact_prefix=artifacts-typelookup-fork-reply/ corpus-typelookup-reply/
```

`-ignore_crashes` is honored only with `-fork`; a non-fork run still aborts on
the first known crash. Fork mode keeps fuzzing and writes many artifacts. Replay
each artifact through a non-fork harness and group by ASan summary before
calling anything new: hundreds of artifacts that all reduce to the same
`deserialize(short&)` SEGV or the same option-padding heap read are one bug, not
coverage.

For an inbound TypeLookup request, the real path is
`RTPS DATA -> MessageReceiver -> StatefulReader -> TypeLookupRequestListener -> TypeLookupManager::receive`.
Use a real participant, get `RTPSParticipantImpl::typelookup_manager()`, and
associate `TypeLookupManager::builtin_request_reader_` with a local
`MessageReceiver`. The field is protected; include all standard headers first,
then wrap only the manager header with `#define protected public`.
Add a `WriterProxyData` for `c_EntityId_TypeLookup_request_writer`, set its
`guid` to the change writer GUID, and call `matched_writer_add_edp`; otherwise
`StatefulReader::process_data_msg` drops the DATA as unmatched. Set the RTPS
header prefix to the victim participant prefix, not zero, because
`MessageReceiver` checks the destination prefix.

This in-process `processCDRMsg` path proves the listener chain. Sending the
same packet over UDP is a separate step; a correct in-process packet can still
fail over UDP if the participant is not enabled, the port is wrong, or the
transport drops the source.

### Level 2.5: manual writer/reader pair

Use this when a built-in writer reports `matched_remote_readers_ > 0` and
`add_change == 1`, but the victim history stays zero and no DATA packet appears.
It isolates the writer and reader from discovery and from the built-in service
configuration.

Create one `RTPSParticipant` with `DiscoveryProtocol::NONE`, create a
`StatefulWriter` and a `StatefulReader` on it, construct both proxy records, and
match them manually:

```cpp
RTPSParticipantAttributes pattr;
pattr.builtin.discovery_config.discoveryProtocol = DiscoveryProtocol::NONE;
Locator_t loc; loc.kind = LOCATOR_KIND_UDPv4; loc.port = 54000;
IPLocator::setIPv4(loc, "127.0.0.1");
pattr.defaultUnicastLocatorList.push_back(loc);

auto* participant = RTPSDomain::createParticipant(0, true, pattr);
auto* rimpl = participant->mp_impl;

WriterAttributes watt; watt.endpoint.topicKind = NO_KEY;
watt.endpoint.reliabilityKind = RELIABLE;
watt.mode = SYNCHRONOUS_WRITER;
ReaderAttributes ratt; ratt.endpoint.topicKind = NO_KEY;
ratt.endpoint.reliabilityKind = RELIABLE;

WriterHistory* wh = new WriterHistory(hatt);
ReaderHistory* rh = new ReaderHistory(hatt);
rimpl->createWriter(&writer, watt, wh, nullptr);
rimpl->createReader(&reader, ratt, rh, &listener);

RemoteLocatorList locators(1, 0);
locators.add_unicast_locator(loc);
ReaderProxyData rpd(1, 0);
rpd.guid = reader->getGuid();
rpd.topic_kind = NO_KEY;
rpd.reliability.kind = RELIABLE_RELIABILITY_QOS;
rpd.durability.kind = VOLATILE_DURABILITY_QOS;
rpd.set_remote_locators(locators, rimpl->network_factory(), true, true);

WriterProxyData wpd(1, 0);
wpd.guid = writer->getGuid();
wpd.topic_kind = NO_KEY;
wpd.reliability.kind = RELIABLE_RELIABILITY_QOS;
wpd.durability.kind = VOLATILE_DURABILITY_QOS;
wpd.set_remote_locators(locators, rimpl->network_factory(), true, true);

writer->matched_reader_add_edp(rpd);
reader->matched_writer_add_edp(wpd);
```

Then add a `CacheChange_t` to `wh` and have the reader listener call the real
generated deserializer. Success looks like:

```text
match writer=1 reader=1
add_change=1
listener=1 reader_history=1
```

If the listener fires, the writer/reader transport works and the remaining gap
is discovery or the built-in writer configuration, not the parser. If it does
not fire, check the proxy locators and `set_remote_locators` arguments first.

Pitfalls:

- `ReaderProxyData` and `WriterProxyData` have no default constructor; pass
  `(max_unicast_locators, max_multicast_locators)` and build a
  `RemoteLocatorList`, not a plain `LocatorList_t`.
- Include `<sstream>` before the `#define private public` / `protected public`
  macros or standard-library headers fail with `__xfer_bufptrs` access errors.
- Use a synchronous writer for the pair. An asynchronous built-in writer can
  queue a change without the isolation test seeing it.
- This proves transport and deserialization, not UDP reachability. Keep the UDP
  claim separate.

A complete compilable harness is in
`templates/manual_stateful_writer_reader.cpp`.

### Level 3: network sender

Use the participant's built-in reply writer, not a user DataWriter:

```cpp
history->create_change(payload.size(), eprosima::fastdds::rtps::ALIVE);
std::memcpy(change->serializedPayload.data, payload.data(), payload.size());
change->serializedPayload.length = payload.size();
history->add_change(change);
```

Wait until `matched_remote_readers_.size() > 0`, not a fixed sleep. A successful
`add_change` is not proof of delivery: verify the victim's
`builtin_reply_reader_history_->getHistorySize()` or capture the UDP packet. If
history stays zero, the deserializer never ran.

## Accessing Fast-DDS internals

Some built-in members are private or protected. Include all standard library
headers first, then use the access macros only around the Fast-DDS headers:

```cpp
#define private public
#define protected public
#include <fastdds/...>
#include "fastdds/domain/DomainParticipantImpl.hpp"
#include "rtps/participant/RTPSParticipantImpl.hpp"
#include "rtps/builtin/BuiltinProtocols.h"
#undef protected
#undef private
```

The chain is:

```text
DomainParticipant::impl_
  -> DomainParticipantImpl::get_rtps_participant()
  -> RTPSParticipant::mp_impl
  -> RTPSParticipantImpl::mp_builtinProtocols
  -> BuiltinProtocols::typelookup_manager_
  -> TypeLookupManager::builtin_reply_writer_ / builtin_reply_reader_
  -> WriterHistory / ReaderHistory and matched counters
```

Include `<sstream>` before the macros. Missing it produces
`__xfer_bufptrs redeclared with public access` because the macro reaches standard
library headers.

## CDR bounds-check bugs to look for

- `Cdr::read_encapsulation()`: option padding can move `end_` before `offset_`;
  `(end_ - offset_)` then underflows and later reads run past the payload.
- `Cdr::xcdr1_deserialize_member_header()`: calls `make_alignment()` before a
  bounds check. `make_alignment()` only does `offset_ += align`, so alignment can
  move the cursor past `end_`; the next `deserialize(short&)` reads out of bounds
  and SEGVs. A malformed TypeLookup request reaches this path.
- `Cdr::xcdr2_deserialize_member_header()`: deserializes the flags field before
  alignment, so the XCDRv1 pre-alignment pattern is absent. Do not assume the
  XCDRv1 PoC transfers; fuzz XCDRv2 separately.
- `Cdr::deserialize_array()` with a 12-byte `GUID_t`: a four-byte payload whose
  CDR encapsulation options are nonzero (for example `00 00 00 27`) overruns the
  payload, and ASan reports a heap-buffer-overflow read in `memcpy`. The all-zero
  option form `00 00 00 00` is rejected cleanly. This is the encapsulation
  padding underflow; reject nonzero option bytes before hunting other paths and
  do not report the option-padding crash as a new bug.
- Grep for `end_ - offset_`, `make_alignment`, `deserialize_array`,
  `read_string`, and `read_wstring` when auditing a new version.

When a public bug blocks the path, patch it locally in the matched-version build,
confirm the original input no longer crashes, then continue fuzzing. Do not
resubmit the public bug.

## Triage

- Minimize with `-minimize_crash=1`; replay the minimized input through level 2.
- An OOB read is a memory-safety bug, but not automatically a release DoS.
  Replay the same packet in a no-ASan shared build before claiming DoS or
  submitting; a 2-byte read past a heap buffer often continues. A write or UAF
  is stronger, but do not claim RCE from an ASan read report alone.
- Record the exact library version, compiler, ASan runtime, payload hex, and the
  manager/reader path in the report.
- A manager-level crash is not network reachability. Feed the same payload
  through a real RTPS DATA path before claiming UDP or remote impact.
