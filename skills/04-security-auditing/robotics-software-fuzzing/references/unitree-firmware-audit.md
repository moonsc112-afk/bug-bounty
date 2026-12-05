# Unitree firmware acquisition and static audit

Use when auditing Unitree Go2, G1, H1, or B2 firmware, or when checking
whether a USRC finding is real. The OTA artifact is a UPK container, and the
full package is often public on Unitree's OSS CDN even when no download page
links it. Venue gates and reward bands live in `report-routes.md`; this file
covers acquisition and code.

## 1. Fetch the package

OSS object pattern:

```
https://unitree-firmware.oss-cn-hangzhou.aliyuncs.com/firmware/release/package_<version>_<model>_<epoch-ms>.upk
```

- Encode `+` in the model as `%2B`. An unencoded plus returns 404.
- The bucket has no public listing; an object GET works, a prefix listing is
  AccessDenied.
- Derive the exact version and timestamp from community code before guessing:
  `gh search code 'package_<version>_<model>'` and reverse-engineering repos
  often quote the extracted path or the OTA path.
- HEAD first: `curl -sIL '<url>' | grep -Ei 'HTTP/|Content-Length|Last-Modified'`.
  A full G1 package is about 1.4 to 2 GB.
- Known full G1 packages: `package_1.5.3.8_G1_Edu+_1782304538844`
  (about 1.97 GB) and `package_1.4.5.0_G1_Edu+_1759976671033`
  (about 1.42 GB). The names came from `legion1581/unitree-mujoco-web`
  and `mercho40/C3PO`; `gh search code` finds the exact basename.

Community secondary-dev packages use Yandex public folders. The folder links
are in `legion1581/unitree_firmware_tools` (`config.py`, `MODEL_FOLDERS`).
List and download through the public API, and keep the leading slash in
`path`:

```
https://cloud-api.yandex.net/v1/disk/public/resources?public_key=<urlencoded-link>&path=/<subdir>&limit=200
https://cloud-api.yandex.net/v1/disk/public/resources/download?public_key=<urlencoded-link>&path=/<file>
```

A secondary-dev zip is not full firmware. It carries patched
`master_service`, `basic_service`, `basic_service_check`, `net-init`, and a
subset of modules. Read its `manifest.json` before treating it as the target.

## 2. Unpack the UPK

UniTEABag v1.8 is the practical tool:

```bash
python UniTEABag.py -r -i package.upk          # header only, works on a partial file
python UniTEABag.py -d -i package.upk -x --extract-to-subfolder
```

- A package contains nested UPKs: outer tar -> `module/<name>/<version>/file/<name>_<version>.upk`.
  Decrypt the module UPK again before reading its files.
- `parse_upk` asserts the full-payload MD5, so it fails on a partial download.
  Read the header manually and decrypt a prefix instead.
- The UPK header is 112 bytes; the payload starts at byte 116 and is TEA
  encrypted in independent 8-byte blocks. `generate_code_key(seed)` returns the
  key pair and `decrypt_chunk_np` decrypts a chunk.
- For a 2 GB package, stream 128 MB chunks into the output tar. Loading the
  whole payload into numpy can exceed RAM.
- The tar is not in `module_order.json` order. Extract the root `package.json`
  early to get the module list, then locate the module you need.
- `tarfile.extractfile(name)` scans all members and raises on a truncated tar.
  Iterate `tf.next()` and call `tf.extractfile(TarInfo)` for early entries.
- `package.json` can sit at the end of the tar. To compare builds without
  downloading the full 1.4 GB, fetch the last 4 MB with a Range request,
  align to the payload (`(start - 116) % 8 == 0`), decrypt with the key from
  the first 112 bytes, then locate `"Commit"` and parse with
  `json.JSONDecoder().raw_decode` from the preceding `{`. This is enough to
  read `ModuleList` and every module version.
- Service JSON files are not the binary. A `webrtc_bridge` package can hold
  only service descriptors while `xfkTon` and `unitreeWebRTCClientMaster` sit
  under the module's `file/unitree/module/...` tree. List the tar before
  concluding a binary is absent.

## 3. Audit surfaces

DDS domain 0 is unauthenticated. Services expose `rt/api/<service>/request`
and dispatch on `api_id` in the request header. Any LAN peer can publish a
request, so every exposed service is a candidate surface.

Python services worth reading first: `chat_go`, `pet_go`, `bashrunner`,
`programming_actuator`. Grep for `eval(`, `exec(`, `subprocess`, `shell=True`,
`os.system`, `popen`, then trace from the DDS or LLM input to the sink.

- **bashrunner**: whitelist is built once with `os.listdir()` at import.
  `args[0]` must match a script name, then it runs
  `subprocess.run(["sh", script, *args])`. There is no `shell=True`, so this
  is not direct command injection. Extra args become positional parameters;
  the shipped scripts use `sudo` and unquoted `$1` to privileged tools, so
  the real exposure is argument injection and physical actions, not shell
  execution. The module ships `mock_sender.py`, which shows the exact DDS
  request shape.
- **chat_go**: the knowledge upload writes
  `f"{knowledge_dir_}/{uid}.md"`. `uid` is not sanitized in older and some
  newer builds, and `_upload_knowledge` passes the request directly to
  `add_knowledge`. Check `save_knowledge`, `del_knowledge_file`, and
  `config_thread._upload_knowledge` in every version. A newer build can still
  carry the same vulnerable code even when a public advisory names an older
  affected range. Both G1 1.4.5.0 (chat_go 1.9.1.62) and G1 1.5.3.8
  (chat_go 1.9.4.31) carry the unsanitized `uid` path.
- **chat_go config API**: every config handler is on `rt/api/gpt/request`
  and dispatches on `api_id` with no auth. Map `self.callbacks_` in
  `g1/config_thread.py` before probing; there are about 23 handlers.
  `1009 GET_LLM_API` returns the `llm_api` dict, including `token`. `1010
  UPDATE_LLM_API` merges the request into `basic_config_['llm_api']`, saves it
  with `save_basic()`, and closes the current WebSocket. `config_wss()` then
  uses `llm_api['api']` when `enable == 1`, and `cmd_action()` queues any
  `action` string from an `answer` message. The result is a persistent LLM
  endpoint hijack with remote action injection, not just a config read.
  On connect, `_init_sesstion()` also sends `sn`, country, language and model,
  user knowledge, and exhibition points to the configured WebSocket, so the
  hijack leaks metadata and user data before any chat message.
  `1006 UPLOAD_KNOWLEDGE` is the path-traversal sink. `1012
  AUTO_NAV_SWITCH_UPDATE` can enable auto navigation when points exist; do not
  treat it as a pure config write. `1016 GESTURE_GET` has a callback signature
  mismatch, so a missing response is a broken handler, not proof of auth.
- **pet_go**: `eval(args[...])` in `action_thread.py`. The action parser regex
  `\b\w+\([^)]*\)` truncates a payload at the first `)`, so nested calls do not
  survive. Do not claim RCE from the eval alone; prove a route that bypasses
  the regex or reaches eval from another producer.
- **vui_service**: ARM64 ELF with imported `system`, `popen`, `execl`, and
  `fork`. Map the call sites; volume and brightness paths format integers and
  are not injection points. The interesting question is whether any string
  from a DDS or UART input reaches a command template.
- **webrtc_bridge**: `xfkTon` and `unitreeWebRTCClientMaster`, signaling on
  TCP 9991. LAN signaling has been unauthenticated in public research. Generic
  HTTP header strings such as `Authentication-Control` come from Boost.Beast
  and are not evidence of an auth gate. Build IDs and a runtime test decide.

Known G1 module deltas: 1.4.5.0 ships chat_go 1.9.1.62, bashrunner 1.0.3.1,
webrtc_bridge 1.0.8.4, vui_service 2.0.4.13; 1.5.3.8 ships 1.9.4.31, 1.0.4.1,
1.1.2.2, and 2.1.0.47. The chat_go path sink is unchanged; do not infer a fix
from a newer version number alone.

## 4. ELF call-site mapping

The Windows REA/Ghidra provider rejects ELF ARM64. Use `pyelftools` plus
`capstone` on the host:

- Map `.rela.plt` entries to `.plt` stubs (header 32 bytes, 16-byte stubs),
  scan `.text` for `bl` to those stubs, and attribute each call to the nearest
  `.symtab` function.
- Resolve `adrp`/`add` pairs to string addresses. This reveals the command
  template and whether the argument is an integer or a raw string.
- A full `llvm-objdump` pass over a multi-MB ARM64 binary can exceed the tool
  timeout. Capstone is faster and gives the same call-site data.

## 5. Emulation before device validation

No robot? Run the actual handler with stubbed runtime modules and stop at that
evidence. This proves the config merge, file write, and next endpoint
selection. It does not prove DDS transport, reconnect, or action execution, and
USRC will not accept it as device reproduction. Do not write a device runbook
until the operator confirms hardware access.

1. Create temp data and config dirs; copy `data/base_config.json` into the data
   dir.
2. Stub `util` with `get_data_dir`, `get_sys_cfg_dir`, `WirelessController_`,
   and `DataReader`; stub `log.logger`; stub `g1.robot.Robot`; stub
   `msg_manage.get_gpt_state`.
3. Register a synthetic package so `g1/__init__.py` never runs:
   `pkg = types.ModuleType("g1"); pkg.__path__ = [<chat_go>/g1]; sys.modules["g1"] = pkg`.
   The real `__init__` imports `vlc` and other runtime-only modules.
4. Import the real `ConfigManager`, instantiate it, and call the real handler
   unbound:
   `ConfigThread._update_llm_api(FakeSelf(), {"enable": 1, "api": "ws://...", "token": "x"})`
   where `FakeSelf.robot.config_manager_` is the real manager and
   `FakeSelf.robot.wss.close()` is a logger.
5. Read `base_config.json` and print the next `config_wss` selection: use
   `api` when `enable == 1`, else the official `API_CHAT_STREAM`.
6. Call the real `add_knowledge` with `uid="../../outside"` and assert the file
   lands outside the knowledge dir.

Expected: `enable` flips to 1, `api` becomes the attacker URL, `wss.close()`
fires, and `outside.md` exists. Label the output as emulation, never as a device
PoC.

Before a device run, run the orchestration script against a mock root:
`ROOT=<sandbox> CHAIN_TMP=<tmp>` with a mock `mscli` and mock upload/probe
scripts. This proves ordering, abort-on-missing-file, marker checks, and
cleanup without hardware. Copy the marker to a separate
`$CHAIN_TMP/hermes_chain_result.txt` before the cleanup trap removes it, or
the only surviving proof is terminal scrollback.

## 6. Device validation over DDS

Validate on your own robot, on a stand, with the operator present. DDS domain
0 has no authentication, so a successful request is itself the access-control
finding. Prefer running the probe on the robot's PC2 over SSH; its services
already have `cyclonedds` and the IDL classes installed. Set the same DDS
config the services use, commonly:

```bash
export CYCLONEDDS_URI=/unitree/etc/cyclonedds.xml
```

Request shapes:

| Service | Topic | api_id | parameter |
|---|---|---|---|
| bashrunner | `rt/api/bashrunner/request` | 1001 | `{"script": "get_whole_packet_version.sh"}` |
| chat_go knowledge | `rt/api/gpt/request` | 1006 | `[{"uid": "<name>", "content": "<text>"}]` |

`bashrunner` ships `mock_sender.py`, which shows the exact object:
`Request_(header=RequestHeader_(identity=RequestIdentity_(0, 1001), lease=RequestLease_(0), policy=RequestPolicy_(1, True)), parameter='{"script": "..."}', binary=[0])`.

Safe first probe: `get_ip_address.sh` is handled in-process and returns the
interface addresses; it does not execute a shell script. Never send
`demarcate_*`, `basic_motorcali_*`, or `motortools.sh` to a live robot.

For `chat_go`, `uid` is interpolated into `f"{knowledge_dir_}/{uid}.md"`. A
`uid` of `../../../../../tmp/hermes_marker` writes `/tmp/hermes_marker.md`
when the sink is live. Check the marker, then remove it. A missing marker is
not proof of a fix: confirm the module version, the knowledge directory, and
that the request was acknowledged.

For the full chain, use `uid`
`../../../../module/bashrunner/command_execution/hermes_chain` to write a
marker script into bashrunner's whitelist directory, restart bashrunner
(`/unitree/sbin/mscli stopservice bashrunner`, then `startservice`), and
invoke `hermes_chain.md` with api_id 1001. The file gets a `.md` suffix and
bashrunner's `sh` execution ignores extensions. Use only a marker script such
as `id > /tmp/hermes_chain_marker`; never calibration or motor scripts.

If `unitree_sdk2py` is absent, use `cyclonedds` plus the module's own
`unitree_api` package. Create a `DomainParticipant(0)`, a `DataWriter` on the
request topic and a `DataReader` on the response topic, then print
`header.identity.api_id`, `header.status.code` and `data`. Reliable, KeepLast
QoS matches both the shipped mock sender and the service readers.

Test the DDS path locally with a mock `cyclonedds` and `unitree_api` package
before touching hardware. It catches import, constructor and message-shape
errors without a robot, and proves the dry run is not the only validated path.
Add a `--content-file` option for multi-line scripts; a command-line argument
cannot carry a heredoc payload cleanly. A reusable runner is in
`templates/unitree_dds_request.py`.

## 7. Report gates

- USRC needs device reproduction. Static analysis, an emulation harness, or a
  scanner result is rejected even when the code path is exact. Confirm the
  operator has the robot and lab access before promising a submission; if not,
  do not build a device runbook or mark the finding ready. Pivot to emulation,
  a vendor internal-reproduction request, or a target with local
  reproducibility.
- No-device disclosure route: send the code references and emulation output to
  `security@unitree.com`, state plainly that no physical test was possible, and
  ask whether the vendor can reproduce internally and whether the finding is
  eligible. Keep the full report, chain scripts, and device runbook out of the
  first email until the vendor confirms safe harbor.
- Public CVEs are not payable. Hunt variants in newer builds, not the same
  public bug under a new version number.
- Persistent remote DoS is Medium and temporary remote DoS is Low in the
  terminal band; neither justifies a campaign.
- Do not submit the same bug to USRC and ZDI. Simultaneous submission is
  rejected by USRC and burns the ZDI option.
- AI-assisted discovery is allowed, but the report needs manual verification,
  impact, full reproduction steps, a verified PoC, request/response or
  execution evidence, and screenshots or video. Unverified AI output is
  rejected.

## 8. Pitfalls

- Do not plan a device campaign before confirming the operator has the hardware.
  Writing runbooks and probe scripts for a robot nobody owns is wasted work;
  ask first, then choose emulation or pivot. WHY: hardware access is a
  target-selection gate, not a late-stage detail.
- Importing `g1.config_manager` normally executes `g1/__init__.py`, which pulls
  `vlc` and other runtime-only modules. Register a synthetic `g1` package with
  `__path__` to skip the initializer instead of stubbing every dependency.
- `ConfigThread` annotations evaluate at import; the `util` stub needs
  `WirelessController_` and `DataReader` or the import fails with `NameError`.
- `+` must be `%2B` in the OSS URL.
- Yandex API `path` values need a leading slash; without it the API answers
  `DiskNotFoundError`.
- Do not confuse a secondary-dev zip with a full firmware package.
- Do not treat a service descriptor as the binary; inspect the module tar.
- Unitree services start through `start-stop-daemon` without `--chuid`, so they
  run with the master service's privileges. Treat every service bug as root.
- A public advisory's affected range is a claim, not proof. Compare the actual
  code in the build you have.
- Do not call a package fixed because its version is newer than the advisory;
  the vulnerable function can be unchanged.
- Run `UniTEABag.py` from the module version directory and pass
  `file/<name>.upk`; a bare filename raises `FileNotFoundError` because the
  module archive sits under `file/`.
- Never present mock DDS, emulation, or sandbox output as device output. If the
  operator does not own the robot, say so in the report header and in the
  vendor email. Fabricated device evidence is worse than a static finding.
