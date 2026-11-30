# Java deserialization lab

A local-only harness for `deserialization-hunt`. It compiles a minimal
`ObjectInputStream` consumer, generates ysoserial payloads, feeds them to the
consumer, and checks that the test command ran.

## Requirements

- JDK 17 or newer (tested on Temurin 21.0.12)
- bash (git-bash, WSL, or Linux)
- curl, only if `ysoserial-all.jar` is missing
- `ysoserial-all.jar` 0.0.6, or let the script download it (59 MB)

Copy this folder to a lab directory before running. The script downloads the
59 MB jar and writes payloads next to the sources.

## Run

```bash
# with an existing jar
YSOSERIAL_JAR=/path/to/ysoserial-all.jar bash run.sh

# or let the script download it next to run.sh
bash run.sh
```

## Expected output

```text
[*] compiling consumer
[*] generating URLDNS
[*] generating CommonsCollections6
[*] payload headers
    urldns.bin 287 bytes, header aced0005
    cc6.bin 1302 bytes, header aced0005
[*] consuming URLDNS (no command expected)
[harness] deserialized java.util.HashMap
[*] consuming CommonsCollections6 (marker expected)
[harness] deserialized java.util.HashSet
[ok] marker: pwned
```

`URLDNS` resolves `oob.example.test`, which does not exist, so the lookup fails
silently. The point is that the deserializer reached the URL object. `CC6`
executes the test command during `readObject`, before the consumer prints the
class name.

## Safety

- The harness only reads local files. It never sends a payload to a network
  target.
- The command is `cmd /c echo pwned> marker.txt` on Windows and
  `touch marker.txt` elsewhere.
- Do not reuse `Vuln.java` as a service. It exists to prove that a payload
  triggers, not to be deployed.
- Do not point generated payloads at hosts outside an authorized scope.

## Why the flags

Java 17 and newer block reflective access to JDK internals. ysoserial needs
`--add-opens` for `java.base/java.net` (URLDNS), `java.base/java.util` (CC6),
and the reflection packages. Without them, generation fails with
`InaccessibleObjectException` before writing any bytes. The consumer uses the
same flags because the gadget chain also reflects into those packages.

## Files

- `Vuln.java`: the consumer.
- `run.sh`: compile, generate, consume, verify.
- `urldns.bin`, `cc6.bin`, `marker.txt`: generated at runtime.

## Extending

Add a chain by copying the two generation lines and changing the payload name.
Keep the test command non-destructive. To test a blind target, replace the
command with a DNS lookup to a unique collaborator host instead of a local
marker.
