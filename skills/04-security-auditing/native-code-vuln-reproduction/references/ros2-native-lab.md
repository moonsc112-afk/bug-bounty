# ROS 2 native lab recipe

Use this only when the target is a ROS 2 / colcon package or a similar CMake
native stack on a local Linux/WSL host.

## Shell setup

- Source the ROS `setup.bash` in a shell without `set -u`; ROS setup files read
  `AMENT_TRACE_SETUP_FILES` and fail under nounset. Use `set -eo pipefail`.
- Write multi-line remote-shell steps to a script file and run them through a
  literal `tr -d '\r' < file | bash -s` pipeline. Nested one-line shell strings
  lose `$var` expansions and silently skip setup steps.
- Use an explicit absolute path for any native program that must read a script
  or fixture; bare `/tmp` is not reliable across the Windows/Linux boundary.
- Never put a heredoc (`cat > helper.py <<'PY' ... PY`) inside a script that is
  piped to `bash -s`. The helper file silently never appears while the loops
  around it still run, so the next step fails on a missing file with no error
  from the write. Author the helper as its own file in a separate step and
  invoke it by absolute path. WHY: the script body and the heredoc share one
  stdin stream, and the failure is silent rather than a parse error.

## Fetching the source

- Clone at the exact tag: `git clone --depth 1 --branch <tag> <repo>`. A shallow clone has one commit, so history diffs and parent-commit builds are not available from it.
- When `git clone` or `codeload.github.com/<repo>/tar.gz/refs/heads/<branch>` stalls or returns an HTML error page, fall back to `https://github.com/<repo>/archive/refs/heads/<branch>.zip`. That endpoint succeeds where codeload 404s.
- Validate every archive before extracting: `gzip -t file.tgz` or `file file.tgz`. A tarball that fails gzip is a 404 body, not a slow transfer, and extracting it leaves an empty tree that later steps treat as a missing package.
- Read the guard file (validator, sanitizer wrapper, checker) in the fetched tag before building. A tag can include the fix even when an advisory lists it as affected.

## Build the instrumented target

```bash
source /opt/ros/<distro>/setup.bash
cd <workspace>
colcon build --packages-up-to <pkg> --parallel-workers 4 \
  --cmake-args \
    -DBUILD_TESTING=OFF \
    -DCMAKE_BUILD_TYPE=RelWithDebInfo \
    -DCMAKE_C_FLAGS='-fsanitize=address -fno-omit-frame-pointer' \
    -DCMAKE_CXX_FLAGS='-fsanitize=address -fno-omit-frame-pointer -Wno-error=maybe-uninitialized' \
    -DCMAKE_EXE_LINKER_FLAGS='-fsanitize=address' \
    -DCMAKE_SHARED_LINKER_FLAGS='-fsanitize=address'
```

- `-DBUILD_TESTING=OFF` avoids missing test-only message packages on a minimal apt install.
- `-Wno-error=maybe-uninitialized` is needed for newer libstdc++ regex headers that trip `-Werror` in otherwise clean code.
- `RelWithDebInfo` sets `NDEBUG` while keeping line numbers, which matches a production build for assert-only guards.
- Rebuild only the changed package with `--packages-select` after fixing build flags; keep the earlier dependency build.

## Reusing the package's own test fixture

When the package ships gtest cases that instantiate the real controller or node,
extend that file instead of transplanting the loop:

- The fixture already moves the object through `init`, `configure`, `activate`,
  `assign_interfaces`, and `update`, so the crash lands in the shipped class.
- Private members (the realtime command buffer, helper methods) are reachable
  through `FRIEND_TEST(Suite, CaseName)` declared in the class; add one
  declaration per new test case.
- Drive the sink with the fixture's own helpers, for example set the realtime
  command buffer, then call the fixture's controller-update loop.
- Add a second case that publishes the malformed message on the controller's
  real topic, spins with the fixture's timeout helper, then calls `update()`.
  That exercises the subscription callback, which usually stores the message
  verbatim, and is the difference between "the function is vulnerable" and "a
  publisher can reach it".
- Run one case with `--gtest_filter='*CaseName*'`; ASan aborts the test process,
  so the non-zero exit plus the report is the evidence.
- A controller package that fails to configure on `ros2_control_cmake` needs
  `apt-get install ros-<distro>-ros2-control-cmake`; controller fixtures also
  want `ros2_control_test_assets` and `control_msgs`, which the ros2-control
  metapackage and `ros2-<distro>-control-msgs` provide.

## Minimal harness CMake

```cmake
cmake_minimum_required(VERSION 3.16)
project(harness CXX)
set(CMAKE_CXX_STANDARD 17)
find_package(<message_pkg> REQUIRED)
add_executable(harness harness.cpp)
target_include_directories(harness PRIVATE ${<message_pkg>_INCLUDE_DIRS})
target_link_libraries(harness ${<message_pkg>_LIBRARIES})
target_compile_options(harness PRIVATE -fsanitize=address -g -O1)
target_link_options(harness PRIVATE -fsanitize=address)
```

Set `ASAN_OPTIONS=detect_leaks=0:abort_on_error=0` so one payload's report is
not confused by unrelated allocator noise.

## Attacker pattern

- Create the publisher with matching reliability and volatile durability.
- Spin until `get_subscription_count() > 0` (with a timeout) before the first send.
- Set a dedicated `ROS_DOMAIN_ID` in both victim and attacker shells.
- Do not set any `ROS_SECURITY_*` variable; the absence is part of the proof.
- Send a correctly sized message first, then the malformed one, so the log shows
  which payload caused the report.
- Lifecycle nodes need `configure` then `activate`; nodes that need TF need a
  static transform publisher for the expected frame pair before activation.

## Testing an upstream header against the installed distro

When the bug lives in a newer header (rolling) while the host only has an older
distro installed, compile the newer header against the installed libraries:

- Put the upstream include directory first in `target_include_directories`,
  before `${rclcpp_INCLUDE_DIRS}` and the message package dirs, so the header
  under test wins over the distro copy.
- Add the upstream `.cpp` files that define symbols the installed library lacks
  to `add_executable`, for example `src/message_event.cpp` when the newer
  `message_event.hpp` calls `systemClockNow()`. Otherwise the compile is clean
  and the link fails on an undefined reference.
- Use `-std=c++20` when the upstream headers use concepts.
- In rolling, the header names are `.hpp` (`subscriber.hpp`, `synchronizer.hpp`),
  and `Subscriber` requires a QoS third argument; the `.h` names and the
  two-argument constructor only exist in older distros.
- Link `src/connection.cpp` as well as `src/message_event.cpp`;
  `SimpleFilter::registerCallback` needs `Connection`'s out-of-line constructor.
- When only a header moved upstream, keep the distro's message types and link
  only the upstream sources the header needs; do not try to build the whole
  upstream package against the older distro.
- Compile with `-DNDEBUG` when the policy asserts a parent or owner that a bare
  harness does not set; that assert is a wiring check, not the bug.

## When ASan stays silent

ASan instruments only code compiled into your translation units. A read that
happens inside a prebuilt shared library, such as `rclcpp::Time::operator-`
consuming a reference into an out-of-bounds object, produces no report. The
uninitialized bytes usually make that library call throw, and the caller returns
before any instrumented store runs, so the process survives and the silence
looks like safety.

Prove the access instead of guessing:

1. Copy the header tree and insert an `fprintf` immediately before the suspect
   expression that prints the template or loop index, `.size()`, `.capacity()`,
   `data()`, and `__asan_address_is_poisoned((void*)(data + i))` (include
   `<sanitizer/asan_interface.h>`).
2. Build against that copy with the same flags. A line showing `i=1 size=1
   poisoned=1` is the proof that the access is out of bounds.
3. If a store is needed to show the address lies outside the allocation, force
   one at the suspect index and capture the report. Label it an address proof,
   not a natural write path.
4. Report exactly what ran: "OOB access proven, write not observed" is a valid
   and honest result. Never upgrade detector-limited silence into a crash claim.

## Heap grooming and layout notes

- ASan quarantines freed blocks, so a malloc/free groom is not reused by the
  next allocation. Set
  `ASAN_OPTIONS=detect_leaks=0:quarantine_size_mb=0:thread_local_quarantine_size_kb=0`
  and confirm reuse by printing the freed pointer and the container's `data()`.
- To recover a private struct's field offsets without changing access, print
  `sizeof(T)` and hexdump a real object, then locate the field by its known
  value; or memcpy a real object into the groom buffer so the layout is exact.
- `#define private public` is not an option: it rewrites access inside libstdc++
  headers and fails on `sstream` redeclared with different access.

## Evidence checklist

- ASan error class and access size.
- Top frame with source file and line; allocation frame if there is one.
- Positive-control output from the same harness and the same live node.
- Exact payload values and the field mapping into the sink.
- Patched-version A/B when claiming the bug is still reachable.
- Raw logs copied into the engagement folder, with a short readable report.

## Hazard classes worth checking in message_filters and rclcpp

- Any callback that converts `header.stamp` into `rclcpp::Time` throws
  `std::runtime_error` for a negative `sec`. message_filters has no try/catch on
  the synchronizer path, and the rclcpp executor catches only
  `rclcpp::exceptions::RCLError`, so one message terminates the process.
  Reproduce with two subscriptions, a valid message on one topic and `sec = -1`
  on the other; expect `terminate ... cannot store a negative time point`.
- Synchronizer policies that keep per-channel state in a vector appended on the
  first message (for example `LatestTime::rates_`) index it with the template
  channel id, so a higher-numbered channel that publishes twice before the
  lower channels initialize reads or writes past the end. Check channel index
  against container size, not just message presence.
- Queue and cache containers keyed on the message stamp grow once per distinct
  stamp when the queue size is zero or unset; treat that as an allocation the
  publisher controls.
- A package's own tests often already document the malicious shape (huge
  width/height, malformed strides). Grep the test tree for the field name
  before claiming a missing validator: if the tests cover it, the class is known
  and the remaining work is reachability, not novelty.
