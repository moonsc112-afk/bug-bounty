# ROS 2 harness recipes

Concrete snippets behind the procedure in SKILL.md. All paths are examples; keep the shape and swap the package.

## WSL runner

The Windows-side script goes to the Hermes scratch dir; the WSL side must not see inline variables or heredocs from the outer command.

```bash
# scratch/hunt.sh (written from the agent, not typed inline)
#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
W=/root/work/harness
mkdir -p "$W"; cd "$W"
# ... build and run, with all variables local to this file
```

```bash
wsl.exe -d Ubuntu-24.04 -- bash -lc "tr -d '\r' < /mnt/c/Users/<user>/AppData/Local/hermes/cache/scratch/hunt.sh | bash -s"
```

A heredoc inside `hunt.sh` that writes a second file is unreliable in this pipe; write each file from the agent, or `cat > file <<'EOF'` at the top of the script and verify with `ls` before relying on it.

## Build an upstream package with ASan

```bash
source /opt/ros/jazzy/setup.bash
cd /root/work/<ws>
colcon build --packages-select <pkg> \
  --cmake-args -DCMAKE_BUILD_TYPE=Debug \
  -DCMAKE_CXX_FLAGS="-fsanitize=address -g -O1 -fno-omit-frame-pointer" \
  -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=address" \
  -DCMAKE_SHARED_LINKER_FLAGS="-fsanitize=address"
source install/setup.bash
ASAN_OPTIONS=detect_leaks=0 ./build/<pkg>/test_<pkg> --gtest_filter='*YourCase*'
```

Missing deps show up as `find_package` errors: `ros-jazzy-ros2-control`, `ros-jazzy-control-msgs`, `ros-jazzy-ros2-control-cmake`, `ros-jazzy-ros2-control-test-assets`, `ros-jazzy-mock-components` when a hardware plugin is needed.

## Inject a test into an upstream fixture

The fixtures already build the controller and drive `update()`. Add a case and, only when a private member must be written, add the friend declaration next to the existing ones:

```cpp
FRIEND_TEST(GpioCommandControllerTestSuite, UnbalancedInterfaceValuesOOB);

TEST_F(GpioCommandControllerTestSuite, UnbalancedInterfaceValuesOOB)
{
  const auto node_options = create_node_options_with_overriden_parameters(
    {{"gpios", gpio_names},
     {"command_interfaces.gpio1.interfaces", std::vector<std::string>{"dig.1"}},
     {"command_interfaces.gpio2.interfaces", std::vector<std::string>{"ana.1"}},
     {"state_interfaces.gpio1.interfaces", std::vector<std::string>{"dig.1"}},
     {"state_interfaces.gpio2.interfaces", std::vector<std::string>{"ana.1"}}}});
  move_to_activate_state(controller_->init(create_ctrl_params(node_options)));

  control_msgs::msg::DynamicInterfaceGroupValues command;
  command.interface_groups = {"gpio1", "gpio2"};   // 2
  command.interface_values.resize(1);               // 1
  command.interface_values[0].interface_names = {"dig.1"};
  command.interface_values[0].values = {1.0};
  controller_->rt_command_.set(command);
  update_controller_loop();
}
```

Topic variant: create a publisher on `std::string(controller_->get_node()->get_name()) + "/commands"`, publish, spin the executor for a few milliseconds, then call `update_controller_loop()`.

## message_filters outside the package

Rolling headers are `.hpp`, need C++20, and the library sources are not header-only:

```cmake
cmake_minimum_required(VERSION 3.16)
project(mf_poc CXX)
set(CMAKE_CXX_STANDARD 20)
find_package(rclcpp REQUIRED)
find_package(geometry_msgs REQUIRED)
add_executable(mf_poc main.cpp
  /root/work/message_filters/src/message_event.cpp
  /root/work/message_filters/src/connection.cpp)
target_include_directories(mf_poc PRIVATE
  /root/work/message_filters/include ${rclcpp_INCLUDE_DIRS} ${geometry_msgs_INCLUDE_DIRS})
target_link_libraries(mf_poc ${rclcpp_LIBRARIES} ${geometry_msgs_LIBRARIES})
```

Minimal LatestTime probe: construct the policy, build a `MessageEvent<M>`, call `add<1>(evt)` twice with no channel-0 message. The second call indexes `rates_[1]` while the vector has one element. Compile with `-DNDEBUG` because `add<i>` asserts `parent_` in debug builds.

End-to-end negative stamp: two `message_filters::Subscriber<geometry_msgs::msg::PoseStamped>` with `rclcpp::QoS(10)`, a `Synchronizer<ApproximateTime>` of depth 10, publish one zero-stamp message on one topic and one with `header.stamp.sec = -1` on the other, then `rclcpp::spin`. Expect `terminate called after throwing ... cannot store a negative time point in rclcpp::Time` and exit 134.

## Reading ASan output

A report inside a header-only template means the access happened in instrumented code. A missing report on an access you know is out of bounds usually means the load happened in an uninstrumented shared library (for example `rclcpp::Time::operator-` in `librclcpp`). Prove the address with a deliberate store, and say in the report which one you actually reproduced.
