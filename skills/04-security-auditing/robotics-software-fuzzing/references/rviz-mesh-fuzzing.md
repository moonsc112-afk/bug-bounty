# RViz mesh loader fuzzing

Target: `rviz_rendering::loadMeshFromMemory` on rolling RViz, or
`rviz_rendering::loadMeshFromResource` on ROS 2 Jazzy. This is the path used by
PointCloud and Marker displays when a mesh arrives inside a message.

## 1. Choose the build path

**Quick path:** install `ros-jazzy-rviz2` and link the harness against the binary
`librviz_rendering.so`. The library is not ASan-instrumented, so only the harness
catches allocator redzones. Good for smoke tests and crash triage, not for a
serious memory-safety campaign.

**Serious path:** build `rviz_rendering` from the Jazzy source with ASan. It takes
roughly five minutes on a 6GB WSL machine with `CMAKE_BUILD_PARALLEL_LEVEL=2`.
Use a Docker sandbox or Simular Box if the machine has less RAM or the build
competes with other jobs.

```bash
source /opt/ros/jazzy/setup.bash
mkdir -p ~/rviz_asan_ws/src
cd ~/rviz_asan_ws/src
git clone --depth 1 -b jazzy https://github.com/ros2/rviz.git
cd ~/rviz_asan_ws
export CMAKE_BUILD_PARALLEL_LEVEL=2
colcon build --packages-select rviz_rendering \
  --cmake-args -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ \
  -DCMAKE_CXX_FLAGS="-fsanitize=address -fno-omit-frame-pointer -g -O1" \
  -DCMAKE_SHARED_LINKER_FLAGS="-fsanitize=address" -DBUILD_TESTING=OFF
```

Use the same compiler for the harness. A clang libFuzzer harness linked against
a g++ ASan library fails with `Your application is linked against incompatible
ASan runtimes`.

## 2. Harness shape

The harness needs Ogre initialized once, a render window, and the
`rviz_rendering` resource group created.

- Load the Ogre GL plugin from the vendor path, for example
  `/opt/ros/jazzy/opt/rviz_ogre_vendor/lib/OGRE/RenderSystem_GL.so`, and set
  `OGRE_PLUGIN_PATH` to the same path.
- Call `Ogre::Root::initialise(false)` and create a hidden 1x1 render window.
- Create the `rviz_rendering` group with
  `Ogre::ResourceGroupManager::createResourceGroup("rviz_rendering")` before the
  first load. Missing it produces `ItemIdentityException: Cannot find a group
  named rviz_rendering`.
- Use a unique resource name per input so the loader cache does not hide a bug.
- Release a loaded mesh with `releaseMeshFromMemory(mesh->getName())` on rolling.
  On Jazzy, remove it from `Ogre::MeshManager` with the `rviz_rendering` group.

Jazzy has no memory API, so write the input to a unique temp file with the
matching extension and call `loadMeshFromResource("file://" + absolute_path)`.
Rolling can take the bytes directly with `loadMeshFromMemory`.

Catch `std::exception` around the load in the fuzz target so Ogre and Assimp
parser errors do not abort the fuzzer. Do not catch in the CLI, where the
exception text is the first triage signal.

## 3. CMake for Jazzy

```cmake
find_package(ament_cmake REQUIRED)
find_package(rviz_rendering REQUIRED)

link_directories(${rviz_rendering_LIBRARY_DIRS})
link_directories(${OGRE_LIBRARY_DIRS})
link_directories(/opt/ros/jazzy/lib)
link_directories(/opt/ros/jazzy/opt/rviz_ogre_vendor/lib)
link_directories(/opt/ros/jazzy/opt/rviz_ogre_vendor/lib/OGRE)
```

Link `rviz_rendering` and `OgreMain` only. Do not link `${OGRE_LIBRARIES}`: the
plugin libraries are named `Plugin_*.so` and `RenderSystem_GL.so`, without the
`lib` prefix, so `-lPlugin_BSPSceneManager` fails.

Runtime:

```bash
export LD_LIBRARY_PATH=/root/rviz_asan_ws/install/rviz_rendering/lib:/opt/ros/jazzy/lib:/opt/ros/jazzy/opt/rviz_ogre_vendor/lib:/opt/ros/jazzy/opt/rviz_ogre_vendor/lib/OGRE:$LD_LIBRARY_PATH
export OGRE_PLUGIN_PATH=/opt/ros/jazzy/opt/rviz_ogre_vendor/lib/OGRE/RenderSystem_GL.so
export LIBGL_ALWAYS_SOFTWARE=1
export ASAN_OPTIONS=detect_leaks=0:abort_on_error=1
xvfb-run -a ./build-asan-gcc/rviz_mesh_cli sample.obj
```

Expected output on a good sample:

```text
mesh=0x... invalid=0
```

## 4. Corpus

Keep one format per run because the file extension selects the parser:
`obj`, `stl`, `ply`, `dae`, `glb`, and Ogre `.mesh`. Good seeds:

- a small cube OBJ with valid vertices and faces;
- a binary and an ASCII STL;
- a minimal ASCII PLY triangle;
- a minimal Collada DAE with one triangle;
- a GLB with valid chunk lengths;
- malformed OBJ with out-of-range or negative face indices;
- empty and header-only files.

For PLY, include `format ascii 1.0`, one vertex element, and one face element.
For DAE, keep one geometry, one visual scene, and one scene instance; malformed
XML is rejected before the mesh loader is reached.

## 5. Run and triage

```bash
FUZZ_EXT=obj MAX_TIME=3600 ./run.sh
```

The run script uses `xvfb-run`, `-rss_limit_mb=4096`, and an artifact directory.
Start with one worker; Ogre and Xvfb are not reliably parallel-safe.

Triage:

1. Save the artifact and read the ASan frame names.
2. Minimize with `-minimize_crash=1`.
3. Reproduce with the CLI and an absolute file path.
4. If the trace is dominated by Assimp, report to Assimp, not Open Robotics.
5. `Ogre::InternalErrorException: Index Buffer: Out of memory` is DoS, not
   memory corruption. Record it as robustness only.
6. An Assimp `ai_assert` in `ScenePreprocessor` or a PLY parser hang is parser
   robustness, not memory corruption. The assertion aborts; a hang produces no
   artifact, so use a per-input timeout. Report to Assimp, not Open Robotics.
7. Heap overflow, OOB write, or info disclosure in `fillIndexBuffer`,
   `AssimpLoader`, or `XYZPCTransformer` is the class worth a ZDI report.

## 6. Reporting

ROS 2 common packages go to `security@openrobotics.org`: two business days for a
response, 90-day disclosure, no cash. If the bug is high-impact and unpatched,
submit to ZDI first. Once a public issue or vendor report exists, ZDI will not
accept it.
