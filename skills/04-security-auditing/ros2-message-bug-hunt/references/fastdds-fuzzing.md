# Fast-DDS and CDR fuzzing

Use when the lead is in the DDS/CDR parser and the goal is memory corruption, not another message-level OOB read.

## Build Fast-DDS with coverage

The upstream fuzz target links an installed Fast-DDS, so the library itself must be instrumented. A target built with `-fsanitize=fuzzer,address` against an uninstrumented library runs blind: libFuzzer prints `WARNING: no interesting inputs were found ... Is the code instrumented for coverage?` and `corp: 1/1b`, so millions of executions prove nothing.

```bash
cmake -S Fast-DDS -B build \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DCMAKE_C_COMPILER=clang \
  -DCMAKE_CXX_COMPILER=clang++ \
  -DBUILD_SHARED_LIBS=ON \
  -DCOMPILE_EXAMPLES=OFF \
  -DBUILD_TESTING=OFF \
  -DEPROSIMA_BUILD=OFF \
  -DTHIRDPARTY_Asio=ON \
  -DAsio_INCLUDE_DIR="$PWD/thirdparty/asio/asio/include" \
  -DCMAKE_PREFIX_PATH=/opt/ros/jazzy \
  -DCMAKE_INSTALL_PREFIX="$PWD/install" \
  -DCMAKE_C_FLAGS="-fsanitize=fuzzer-no-link,address" \
  -DCMAKE_CXX_FLAGS="-fsanitize=fuzzer-no-link,address -fno-omit-frame-pointer -Wno-error -Wno-error=exceptions -DFUZZING_BUILD_MODE_UNSAFE_FOR_PRODUCTION"
cmake --build build -j"$(nproc)"
cmake --install build
```

Why each flag matters:

- `fuzzer-no-link` instruments the library for coverage without adding a `main`; the target adds `-fsanitize=fuzzer`.
- `FUZZING_BUILD_MODE_UNSAFE_FOR_PRODUCTION` makes `MessageReceiver::processCDRMsg` skip `participant_->getGuid()`. Without it the harness dereferences a null participant and crashes at the first input. That crash is a harness artifact, not a Fast-DDS bug.
- `-Wno-error=exceptions` handles Fast-DDS's clang `-Wexceptions` warning; plain `-Wno-error` is not always enough because the project appends its own `-Werror`.

Build the target in its own directory. The target CMake uses `CMAKE_SOURCE_DIR` as the fuzz directory, so add the library's internal include roots explicitly:

```bash
export LIB_FUZZING_ENGINE=-fsanitize=fuzzer
cmake -S Fast-DDS/fuzz/C++/fuzz_processCDRMsg -B fuzz-build \
  -DCMAKE_CXX_COMPILER=clang++ \
  -DCMAKE_PREFIX_PATH="$PWD/install;/opt/ros/jazzy" \
  -DCMAKE_CXX_FLAGS="-fsanitize=address -fno-omit-frame-pointer -I$PWD/Fast-DDS/src/cpp -I$PWD/Fast-DDS/src/cpp/rtps/messages"
cmake --build fuzz-build -j"$(nproc)"
```

Do not put `-fsanitize=fuzzer` in `CMAKE_CXX_FLAGS`: CMake's try-compile links the fuzzer main into a test program that has no `LLVMFuzzerTestOneInput`, and configuration fails. Put it in `LIB_FUZZING_ENGINE` for the target link step.

## Run and read the result

```bash
LD_LIBRARY_PATH="$PWD/install/lib:/opt/ros/jazzy/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
ASAN_OPTIONS=detect_leaks=0:abort_on_error=1:symbolize=1 \
./fuzz-build/fuzz_processCDRMsg \
  -max_total_time=300 -jobs=4 -workers=4 \
  -rss_limit_mb=2048 -max_len=64000 -timeout=10 \
  -use_value_profile=1 -artifact_prefix=artifacts/ \
  -print_final_stats=1 corpus/
```

A healthy run shows `cov:` rising, `new_units_added` > 0, and a corpus larger than the seed set. `corp: 1/1b` with the coverage warning means the build is blind; fix the instrumentation before interpreting the run.

Triage artifacts by primitive, not by crash count:

- `WRITE of size`, `heap-use-after-free`, `stack-buffer-overflow` on a write, or a controllable `SEGV` are RCE candidates.
- `READ of size`, heap-buffer-overflow read, and `SEGV` on a fixed low address are DoS or harness artifacts.
- Re-run each artifact with `-runs=1` and symbolize; minimize only after confirming the primitive.

## Narrow CDR target

A full RTPS fuzz target is broad. A smaller Fast-CDR harness exercises string and sequence length parsing directly:

```cpp
#include <fastcdr/Cdr.h>
#include <fastcdr/FastBuffer.h>

extern "C" int LLVMFuzzerTestOneInput(const uint8_t * data, size_t size) {
  if (size < 4 || size > 4096) return 0;
  eprosima::fastcdr::FastBuffer buffer(
    reinterpret_cast<char *>(const_cast<uint8_t *>(data)), size);
  eprosima::fastcdr::Cdr cdr(buffer);
  try {
    uint32_t n; std::string s; std::wstring ws; std::vector<uint8_t> bytes;
    cdr.deserialize(n); cdr.deserialize(s); cdr.deserialize(ws); cdr.deserialize(bytes);
  } catch (const std::exception &) {}
  return 0;
}
```

```bash
clang++ -O1 -g -fsanitize=fuzzer,address -fno-omit-frame-pointer \
  -I/opt/ros/jazzy/include/fastcdr cdr_fuzz.cpp \
  -L/opt/ros/jazzy/lib -lfastcdr -Wl,-rpath,/opt/ros/jazzy/lib \
  -o cdr_fuzz
```

`std::wstring` matters: `Cdr::read_wstring` computes `uint32_t bytes_length = length * 2`; a length of `0x80000001` wraps to 2, passes the buffer check, then `resize(length)` requests about 8 GB. The reproduction is `libFuzzer: out-of-memory (malloc(8589934600))`. This is OOM/DoS, not memory corruption, and an upstream public fix PR for the same overflow makes it a non-paid lead; check upstream history before writing it up.

This is a baseline for Fast-CDR, not for ROS 2 message deserialization. To test real message types, call the `rosidl_typesupport_fastrtps_cpp` `cdr_deserialize` callback for a concrete type support handle.

## ROS 2 message CDR target

Do not claim coverage of ROS 2 deserialization from the generic Fast-CDR harness. The real callback lives in the generated type support library:

```cpp
#include <fastcdr/Cdr.h>
#include <fastcdr/FastBuffer.h>
#include <rosidl_typesupport_fastrtps_cpp/message_type_support.h>
#include <rosidl_typesupport_fastrtps_cpp/message_type_support_decl.hpp>

template<typename MessageT>
bool deserialize(const uint8_t * data, size_t size)
{
  const rosidl_message_type_support_t * ts =
    rosidl_typesupport_fastrtps_cpp::get_message_type_support_handle<MessageT>();
  const auto * callbacks =
    static_cast<const message_type_support_callbacks_t *>(ts->data);

  eprosima::fastcdr::FastBuffer buffer(
    reinterpret_cast<char *>(const_cast<uint8_t *>(data)), size);
  eprosima::fastcdr::Cdr cdr(buffer);

  MessageT message;
  return callbacks->cdr_deserialize(cdr, &message);
}
```

Call this for each type in its own `try/catch (const std::exception &)`:

- `sensor_msgs::msg::Image`
- `sensor_msgs::msg::CompressedImage`
- `tf2_msgs::msg::TFMessage`
- `sensor_msgs::msg::PointCloud2`
- `nav_msgs::msg::OccupancyGrid`
- `sensor_msgs::msg::CameraInfo`
- `sensor_msgs::msg::NavSatFix`
- `nav_msgs::msg::Path`
- `geometry_msgs::msg::PoseArray`
- `sensor_msgs::msg::LaserScan`
- `sensor_msgs::msg::Imu`
- `nav_msgs::msg::Odometry`
- `sensor_msgs::msg::JointState`

`OccupancyGrid` is in `nav_msgs`, not `sensor_msgs`. Add each package's include root and typesupport library explicitly; a missing `geometry_msgs` or `std_msgs` include fails at the first generated header:

```bash
clang++ -O1 -g -fsanitize=fuzzer,address -fno-omit-frame-pointer \
  -I/opt/ros/jazzy/include/sensor_msgs \
  -I/opt/ros/jazzy/include/nav_msgs \
  -I/opt/ros/jazzy/include/tf2_msgs \
  -I/opt/ros/jazzy/include/geometry_msgs \
  -I/opt/ros/jazzy/include/std_msgs \
  -I/opt/ros/jazzy/include/builtin_interfaces \
  -I/opt/ros/jazzy/include/service_msgs \
  -I/opt/ros/jazzy/include/rosidl_typesupport_fastrtps_cpp \
  -I/opt/ros/jazzy/include/rosidl_runtime_c \
  -I/opt/ros/jazzy/include/rosidl_runtime_cpp \
  -I/opt/ros/jazzy/include/rcutils \
  -I/opt/ros/jazzy/include/rosidl_typesupport_interface \
  -I/opt/ros/jazzy/include/fastcdr \
  ros_cdr_fuzz.cpp \
  -L/opt/ros/jazzy/lib \
  -lsensor_msgs__rosidl_typesupport_fastrtps_cpp \
  -lnav_msgs__rosidl_typesupport_fastrtps_cpp \
  -ltf2_msgs__rosidl_typesupport_fastrtps_cpp \
  -lgeometry_msgs__rosidl_typesupport_fastrtps_cpp \
  -lrosidl_typesupport_fastrtps_cpp -lfastcdr \
  -Wl,-rpath,/opt/ros/jazzy/lib \
  -o ros_cdr_fuzz
```

`FastBuffer` has no size-only constructor. Allocate a `std::vector<char>` and pass `storage.data(), storage.size()`.

## Valid CDR seeds

Random bytes rarely reach the type-specific fields. Generate seeds with the matching `cdr_serialize` callback:

```cpp
std::vector<char> storage(1024 * 1024);
eprosima::fastcdr::FastBuffer buffer(storage.data(), storage.size());
eprosima::fastcdr::Cdr cdr(buffer);
const auto * callbacks =
  static_cast<const message_type_support_callbacks_t *>(ts->data);
callbacks->cdr_serialize(&message, cdr);
std::ofstream out(path, std::ios::binary);
out.write(buffer.getBuffer(), cdr.get_serialized_data_length());
```

Serialize a small valid instance of each type: one transform, a 2x2 occupancy grid, a 1-point cloud, a 4-byte image, and so on. Also seed the nested shapes: `Path` with one `PoseStamped`, `PoseArray` with one pose, `LaserScan` with two ranges, `Imu` with a unit quaternion, `Odometry` with one pose and twist, and `JointState` with two names and matching arrays. Empty corpora start around `cov: 60` and grow slowly; valid seeds are what make the campaign meaningful.

## Generated DDS builtin type target

A generic CDR target does not exercise the generated DDS builtin deserializers. Build a narrow TypeLookup harness against the Fast-DDS install when the lead is in builtin type discovery:

```cpp
#include <fastcdr/Cdr.h>
#include <fastcdr/FastBuffer.h>
#include "fastdds/builtin/type_lookup_service/detail/TypeLookupTypesPubSubTypes.hpp"

extern "C" int LLVMFuzzerTestOneInput(const uint8_t * data, size_t size) {
  if (size < 4 || size > 65536) return 0;
  eprosima::fastdds::rtps::SerializedPayload_t payload(static_cast<uint32_t>(size));
  std::memcpy(payload.data, data, size);
  payload.length = static_cast<uint32_t>(size);
  try {
    eprosima::fastdds::dds::builtin::TypeLookup_Reply reply;
    eprosima::fastdds::dds::builtin::TypeLookup_ReplyPubSubType type;
    type.deserialize(payload, &reply);
  } catch (const std::exception &) {}
  return 0;
}
```

`TopicDataType::deserialize` takes `SerializedPayload_t`, not a `Cdr`; the generated implementation calls `read_encapsulation()` itself. Link the generated headers from the source tree and `libfastdds` from the install tree:

```bash
clang++ -O1 -g -fsanitize=fuzzer,address -fno-omit-frame-pointer \
  -Iinstall/include -Isrc/cpp \
  -Isrc/cpp/fastdds/builtin/type_lookup_service/detail \
  -I/opt/ros/jazzy/include/fastcdr \
  typelookup_fuzz.cpp \
  -Linstall/lib -lfastdds -L/opt/ros/jazzy/lib -lfastcdr \
  -Wl,-rpath,"$PWD/install/lib" -Wl,-rpath,/opt/ros/jazzy/lib \
  -o typelookup_fuzz
```

Seed with a four-byte encapsulation header (`00 01 00 00` for little-endian). A four-byte header such as `00 00 00 4d` reaches `Cdr::deserialize_array` with `end_` moved before `offset_`: `read_encapsulation()` subtracts attacker-controlled `option_align` from `end_`, `end_ - offset_` underflows, and a 12-byte `GUID_t` copy reads past the four-byte heap allocation. This is an OOB read/DoS, not a write primitive.

The same underflow is publicly reported upstream; confirm the Fast-CDR issue before treating a new call site as a novel finding. The useful follow-up is to patch the option-alignment guard locally, then fuzz for a different bug rather than re-reporting the known one.

## Before blaming the parser, check the guards

These paths already validate lengths; do not report a missing check without reading them:

- `MessageReceiver::readSubmessageHeader` rejects `msg->pos + length > msg->length` and bounds the 4-byte header.
- `Cdr::read_string` only returns a pointer when `(end_ - offset_) >= length`.
- `Cdr::read_wstring` is the exception: it checks `bytes_length` after a 32-bit `length * 2` multiplication; a wrapped length bypasses the check and requests an 8 GB allocation. Triage it as OOM/DoS, not RCE.
- `Cdr::deserialize(std::vector)` checks `sequence_length` against the remaining buffer before `resize`.
- `proc_Submsg_InfoSRC` only parses when `submessageLength == INFO_SRC_SUBMSG_LENGTH`.

A no-crash campaign is a baseline, not proof of safety. Local 8-worker 2-hour runs reached about 7.6 million executions at roughly 1,050 exec/s; the Fast-DDS target reached about 1.95 million. A 16 vCPU, 12-24 hour campaign is the minimum for a meaningful RCE search.
