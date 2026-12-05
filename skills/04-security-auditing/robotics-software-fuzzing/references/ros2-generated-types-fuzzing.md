# ROS 2 generated message deserialization fuzzing

Use this when the target is a generated ROS 2 message type rather than an RTPS
packet parser. The harness deserializes a `SerializedMessage` through
`rclcpp::Serialization<T>`, which reaches the generated type support and
Fast-CDR code.

This is a local, single-message harness. It is not a remote proof and should not
be presented as a ZDI or vendor payout path without a real transport and
reachability test.

## Package harness

Use an `ament_cmake` package with `rclcpp` and the message packages as
dependencies. Build the fuzzer target with libFuzzer only on that target:

```cmake
add_executable(fuzz_types fuzz_types.cpp)
target_compile_options(fuzz_types PRIVATE
  -fsanitize=fuzzer-no-link,address -fno-omit-frame-pointer -g -O1)
target_link_options(fuzz_types PRIVATE -fsanitize=fuzzer,address)
ament_target_dependencies(fuzz_types
  rclcpp sensor_msgs geometry_msgs nav_msgs std_msgs)
```

Do not put `-fsanitize=fuzzer` in global linker flags; it adds a second `main` to
non-fuzzer targets.

## Type selection and payload

The first byte of a serialized ROS 2 message is the CDR encapsulation byte,
usually `0x00`, so selecting the type with `data[0] % N` always chooses type 0.
Use a selector byte that is not part of the CDR payload:

```cpp
const uint8_t type = data[0] % N;
const uint8_t * payload = data + 1;
const size_t payload_size = size - 1;

if (payload_size < 4 || payload[2] != 0 || payload[3] != 0) {
    return 0;
}
```

Deserialize `payload, payload_size`, not the original input. The option-byte
filter skips the known encapsulation-padding out-of-bounds read so the campaign
reaches other fields.

## Deserialize one type

```cpp
rclcpp::SerializedMessage serialized(payload_size);
auto & rcl = serialized.get_rcl_serialized_message();
std::memcpy(rcl.buffer, payload, payload_size);
rcl.buffer_length = payload_size;

rclcpp::Serialization<T> serialization;
T message;
serialization.deserialize_message(&serialized, &message);
```

Wrap every case in `try/catch (...)`; malformed data can throw.

## Valid seeds

Random inputs are rejected before they reach fields. Generate one seed per type
with a companion executable using the same `rclcpp::Serialization<T>` API:

```cpp
rclcpp::Serialization<T> serialization;
rclcpp::SerializedMessage serialized;
serialization.serialize_message(&message, &serialized);

std::ofstream out(path, std::ios::binary);
const uint8_t selector = type_index;
out.write(reinterpret_cast<const char *>(&selector), 1);
out.write(reinterpret_cast<const char *>(
    serialized.get_rcl_serialized_message().buffer),
    serialized.get_rcl_serialized_message().buffer_length);
```

Use default-constructed messages for the first pass. Cover `sensor_msgs`,
`geometry_msgs`, `nav_msgs`, and `std_msgs` before adding custom layouts.

## Build, seed, run

```bash
source /opt/ros/jazzy/setup.bash
cd /root/ros2_type_fuzz_ws
colcon build --packages-select type_fuzz \
  --cmake-args -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_BUILD_TYPE=RelWithDebInfo
source install/setup.bash
./install/type_fuzz/lib/type_fuzz/make_seeds
./install/type_fuzz/lib/type_fuzz/fuzz_types \
  -max_total_time=600 -rss_limit_mb=2048 \
  -artifact_prefix=artifacts-type-long/ corpus/
```

The `source install/setup.bash` is required; without it the binary cannot find
`librclcpp.so`.

## Limits

System ROS libraries are usually not instrumented with ASan. This harness
instruments the fuzzer and header code only. An OOB inside a prebuilt generated
type support library may appear as a plain SIGSEGV or may be missed entirely.
For deep coverage, rebuild the message type support with ASan or reproduce the
defect through a matched Fast-CDR build.

A clean 31-second smoke run of 542,102 executions is only a baseline. It is not
a robustness claim and does not justify a payout submission.
