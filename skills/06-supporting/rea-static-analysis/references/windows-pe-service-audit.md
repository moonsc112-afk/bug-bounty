# Windows PE service audit with REA

Use when a signed Windows binary installs or runs a service, and the question is whether the service ACL or its command line is a privilege-escalation surface. The target is usually a vendor updater, installer helper, or privileged broker.

## 1. Find the service install function

Start from an install-error string or the service name, not from a guessed symbol.

1. `mcp__rea__search_strings` with `detail: "complete"` and a literal such as `Failed to add the ACE to our service's ACL`. `detail: "summary"` gives a count but omits the address; complete is required before `xrefs`.
2. `mcp__rea__xrefs` on that address. The direct hits are inside the install function.
3. `mcp__rea__analyze_function` on one hit with `detail: "summary"` to get the containing `procedure_address` and code size.
4. `mcp__rea__procedure_pseudo_code` with `detail: "complete"` on that procedure. Read the exact service calls and constants.

What to extract:

- `CreateServiceW`: desired access, service type, start type, error control, binary path.
- `ChangeServiceConfigW`: account (`LocalSystem`), start type, binary path.
- `SetEntriesInAclW`: the `EXPLICIT_ACCESS` mask and trustee SID.
- `SetServiceObjectSecurity`: which security information is replaced.

Resolve every `CALL qword ptr [0x...]` with `mcp__rea__inspect_address_context`. The result names the IAT slot, for example `PTR_SetEntriesInAclW_...` or `PTR_SetServiceObjectSecurity_...`, which is stronger evidence than guessing from the call site.

## 2. Decode the service ACL mask

| Mask | Rights |
|---|---|
| `0x0001` | `SERVICE_QUERY_CONFIG` |
| `0x0002` | `SERVICE_CHANGE_CONFIG` |
| `0x0004` | `SERVICE_QUERY_STATUS` |
| `0x0010` | `SERVICE_START` |
| `0x0020` | `SERVICE_STOP` |
| `0x0040` | `SERVICE_PAUSE_CONTINUE` |
| `0x0080` | `SERVICE_INTERROGATE` |
| `0x0100` | `SERVICE_USER_DEFINED_CONTROL` |
| `0x20000` | `READ_CONTROL` |
| `0xF01FF` | `SERVICE_ALL_ACCESS` |

`0x20070` is `READ_CONTROL | SERVICE_START | SERVICE_STOP | SERVICE_PAUSE_CONTINUE`. It does **not** include `SERVICE_CHANGE_CONFIG`, so a standard user cannot rewrite the binary path. That closes the DACL-reconfiguration LPE, but not every service path.

## 3. Trace caller-supplied start arguments

`SERVICE_START` is still a boundary. A caller can pass arguments to `StartServiceW`, and the service main may append them to a fixed command line before `CreateProcessW`.

1. `mcp__rea__xrefs` on `CreateProcessW` (or the wrapper function) and `mcp__rea__analyze_function` to identify the wrapper.
2. `mcp__rea__procedure_references` with `direction: "incoming"` on the wrapper. Follow each caller.
3. One caller is usually the service main; another is the client trigger. Read where the client gets `argv` and which `OpenServiceW` access mask it requests.
4. Read the service main's command construction. A pattern like `-Commandlet=<fixed> -RanAsService <argv>` means caller args reach the spawned process.

Access-mask nuance: the stock client may request `SERVICE_START | SERVICE_QUERY_STATUS` (`0x14`) while the ACL grants only `0x20070` (no `QUERY_STATUS`), so the stock client fails for a standard user. A custom caller can open with `SERVICE_START` only and still call `StartServiceW` with arguments. Do not close the lead because the vendor client fails; check the ACL bit and the custom-caller path.

Confirm dynamically in a disposable Windows VM: install the service, start it with a marker path, and read the marker's `whoami /groups`. A `High Mandatory Level` or `System Mandatory Level` line plus a successful `C:\Windows\System32` write is the proof. `user=` alone does not distinguish an elevated same-user token from a standard user.

A bare marker path is a weak probe. If the service transitions `START_PENDING` to `STOPPED` without running it, the service may expect the vendor's command grammar (`-newinstancecommand=...`, a commandlet name, quoted arguments) rather than a path. Treat that as inconclusive, not as proof the service ignores caller arguments. Invoking the same binary from a console with service-only flags can exit with an elevation/service error (for example 12) and proves nothing. Decompile the argument parser and replay the exact shape before closing the lead.

## 4. String names are not roles

A path literal can be a log file, not a package. If a function builds `<dir>/Updater.egu`, opens it, and writes `ReturnCode=` and `ReturnError=`, it is a logger. Decompile the referencing function before forming an update-package hypothesis, and retract the hypothesis in the same pass when the code disproves it.

## 5. Evidence gate

Record the binary SHA256, the install function address, the exact ACL mask, the trustee SID, the API sequence, and the dynamic marker. A DACL table alone proves configuration, not escalation; a service name alone proves nothing. Keep the lead out of the report until the marker shows the privilege level.

## 6. .NET NativeAOT service: dynamic gRPC before Ghidra

When a signed service EXE has no CLR metadata, ILSpy or `sfextract` reports
"not a .NET executable" or "does not contain managed metadata", and strings show
`System.Private.CoreLib`, do not spend the session on a Ghidra auto-analysis of
the whole image. A multi-megabyte NativeAOT binary can exceed the MCP call
budget and return only imports and strings. Use the client to recover the
contract and exercise the service dynamically.

1. Recover the service contract from the client. In the Electron app, search
   the generated gRPC module (`*_grpc_pb.js`, `*_pb.js`, or the bundled
   `install_service` code) for the service name, method name, and request
   fields (`pkgPath`, `logFolder`, `actionType`, `propertiesMap`). The field
   numbers are in the `case 1:` / `case 2:` serializers or the `toObject`
   method. Write a minimal `.proto`.
2. Start the service as a console host in a disposable VM:
   `<service>.exe --urls http://127.0.0.1:<port>`. Confirm it listens. A
   `UseWindowsService` host still runs the same gRPC pipeline in console mode;
   record the run as a console-host test, not as an installed-service test.
3. Call it with a local, non-service client:
   `grpcurl -plaintext -proto <service>.proto -d '{"pkgPath":"C:/Windows/notepad.exe","logFolder":"C:/temp/log","actionType":0}' 127.0.0.1:<port> <package>.<Service>/<Method>`.
   Use forward slashes in JSON; a Windows backslash is a JSON escape and
   grpcurl fails before the call.
4. Read the service console log together with the gRPC response. A caller check
   often prints `Caller name:` and `not trusted publisher for:`; a response of
   `{"status":-1,"message":"Invalid caller."}` is a negative result, not a
   harness failure.
5. If the service rejects the custom caller, close the privilege-escalation
   lead and record the exact response and log line. The caller validation is the
   control working. Do not report a local privilege escalation that the service
   refused.
6. Reflection is often unimplemented on NativeAOT services; `grpcurl list`
   returning `Unimplemented` does not mean the service is broken. Use the
   extracted proto, not reflection.

