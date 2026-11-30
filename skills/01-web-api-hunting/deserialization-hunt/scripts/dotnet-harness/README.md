# .NET deserialization lab (BinaryFormatter callback)

Local-only harness for `deserialization-hunt`. It demonstrates that
`BinaryFormatter` runs `[OnDeserialized]` code before `Deserialize` returns.

## What it does

1. compiles `Payload.cs`, `Make.cs`, and `Vuln.cs`
2. serializes an `Exploit` object with a callback
3. deserializes it with `Vuln.exe`
4. checks `marker.txt`

Copy this folder to a lab directory before running. The scripts write `.exe`,
`payload.bin`, and `marker.txt` next to the sources.

## Run

WSL, Linux, or Mono:

```bash
apt-get install -y mono-complete
bash run.sh
```

Windows .NET Framework:

```powershell
powershell -ExecutionPolicy Bypass -File run.ps1
```

## Expected output

Tested on Mono 6.8 and .NET Framework 4.8:

```text
[harness] wrote 104 bytes
    header 0001000000ffffff
[harness] deserialized Exploit
[ok] marker: pwned
```

The header is `00 01 00 00 00 FF FF FF FF`, the BinaryFormatter stream marker.

## What this is not

This is a callback gadget, not a ysoserial.net library chain. ysoserial.net
v1.36 fails under Mono 6.8 on this host:

- `TypeConfuseDelegate`: `NullReferenceException`
- `ActivitySurrogateSelectorFromFile`: `NotSupportedException: Collection is read-only`

Use a Windows VM or a Windows CI runner for real chains. Windows Defender blocks
the release zip on the host (file present, read denied); download it inside the
VM or use a scoped exclusion, and never disable Defender globally.

## Safety

- Local files only. The payload is written to `payload.bin` and read by
  `Vuln.exe`; nothing is sent over the network.
- The callback writes `marker.txt` with `pwned`.
- Do not reuse `Vuln.exe` as a service.
- Do not point generated payloads at hosts outside an authorized scope.

## Files

- `Payload.cs`: serializable class with an `[OnDeserialized]` callback.
- `Make.cs`: serializes the payload.
- `Vuln.cs`: deserializes the payload.
- `run.sh`: Mono path.
- `run.ps1`: Windows .NET Framework path with `csc.exe`.
