# Windows Android toolchain for APK review

Verified on this host with git-bash, Windows 11, JDK 17, and an E: drive with space. The goal is a headless-capable SDK plus AVD and a working Frida path, without installing Android Studio.

## Layout

```text
E:/Android/Sdk                 ANDROID_HOME
E:/Android/avd                 ANDROID_AVD_HOME
E:/Android/jdk-17.0.20.1+1     JAVA_HOME for sdkmanager/avdmanager
E:/audit/android-apk           notes, env.sh, reports
```

Do not put the SDK or AVDs on C:. Android Studio is optional; the command-line tools plus the emulator are enough.

## Environment file

Create `E:/audit/android-apk/env.sh` and source it in each session:

```bash
export JAVA_HOME="E:/Android/jdk-17.0.20.1+1"
export ANDROID_HOME="E:/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_AVD_HOME="E:/Android/avd"
export PATH="$PATH:/e/Android/Sdk/cmdline-tools/latest/bin:/e/Android/Sdk/platform-tools:/e/Android/Sdk/emulator:/e/usr/local"
export ADB="$ANDROID_HOME/platform-tools/adb.exe"

emu() { cmd /c "E:\Android\Sdk\emulator\emulator.exe" -avd pixel_api35 -writable-system -no-snapshot -gpu host "$@"; }
emu_headless() { cmd /c "E:\Android\Sdk\emulator\emulator.exe" -avd pixel_api35 -no-window -no-audio -no-boot-anim -gpu swiftshader_indirect -no-snapshot "$@"; }
frida_start() { "$ADB" shell "setsid /data/local/tmp/frida-server >/dev/null 2>&1 &"; }
sdkmanager() { cmd /c "E:\Android\Sdk\cmdline-tools\latest\bin\sdkmanager.bat" "$@"; }
avdmanager() { cmd /c "E:\Android\Sdk\cmdline-tools\latest\bin\avdmanager.bat" "$@"; }
```

`PATH` needs MSYS-style `/e/...` entries for bash command lookup. Native tools still take `E:/...` paths. The .bat wrappers (`sdkmanager`, `avdmanager`) are not executable by bash directly, hence the functions around `cmd /c`.

## Install SDK packages

Download the current command-line tools zip from the Android cmdline-tools release page, for example:

```bash
curl -L -o cmdline-tools.zip "https://dl.google.com/android/repository/commandlinetools-win-<build>_latest.zip"
mkdir -p E:/Android/Sdk/cmdline-tools
unzip -q cmdline-tools.zip -d /tmp/cmdline-tools
cp -r /tmp/cmdline-tools/cmdline-tools/* E:/Android/Sdk/cmdline-tools/latest/
```

Accept licenses, then install the packages:

```bash
sdkmanager --licenses
sdkmanager "platform-tools" "emulator" "platforms;android-35" "build-tools;35.0.0" "system-images;android-35;google_apis;x86_64"
```

Use `google_apis`, not `google_play`, when `adb root` is needed. Google Play images block `adb root`.

Check acceleration:

```bash
emulator -accel-check
```

Expect `WHPX ... is installed and usable` on this host. If acceleration is missing, fix virtualization before creating the AVD.

## Create and boot the AVD

This exact form worked. Do not add `--sdk_root`; it makes avdmanager print help. Do not quote the package path inside the cmd string; quoting produced "Package path is not valid" in this shell.

```bash
avdmanager create avd -n pixel_api35 -k system-images;android-35;google_apis;x86_64 -d pixel_7 -f
emulator -list-avds
```

Headless boot:

```bash
emu_headless
# or:
cmd /c "E:\Android\Sdk\emulator\emulator.exe" -avd pixel_api35 -no-window -no-audio -no-boot-anim -gpu swiftshader_indirect -no-snapshot
```

Verify boot:

```bash
adb devices -l
adb shell getprop sys.boot_completed   # expect 1
adb shell getprop ro.build.version.release
```

`adb root` should return a root shell. `adb remount` can fail with `Device must be bootloader unlocked` on a Google APIs image; that is expected, and `adb root` still works. Do not plan on remount for a system CA. Use `apk-mitm`, Frida pinning bypass, or a user CA when the app trusts one.

## Frida server

The client and server must match versions. Download the server for the emulator ABI, push it, and start it as root:

```bash
frida --version
curl -L -o frida-server.xz "https://github.com/frida/frida/releases/download/<version>/frida-server-<version>-android-x86_64.xz"
unxz -f frida-server.xz
adb push frida-server /data/local/tmp/
adb shell chmod 755 /data/local/tmp/frida-server
adb shell "setsid /data/local/tmp/frida-server >/dev/null 2>&1 &"
frida-ps -U
```

`frida-ps -U` listing Android processes is the end-to-end proof that the server, root shell, and USB bridge all work.

## Host tools

```bash
python -m pip install --upgrade frida-tools objection apkleaks apkid frida-dexdump mitmproxy
npm install -g apk-mitm
```

`apk-mitm` lands in the npm global prefix. Find it with `npm prefix -g` and add that directory to PATH; it is not always the user's `%APPDATA%\npm`.

## Verification checklist

- `sdkmanager --list_installed` shows platform-tools, emulator, platform, build-tools, and the system image.
- `emulator -list-avds` shows the AVD.
- `adb shell getprop sys.boot_completed` returns `1`.
- `adb root` returns `uid=0(root)`.
- `frida-ps -U` lists processes.
- `mitmdump --version`, `objection --version`, `apkid --version`, and `apkleaks --help` run.
- `apk-mitm --help` runs from the npm global prefix.

## Pitfalls

- Bash command lookup does not use `E:/...` PATH entries. Add `/e/...` entries for bash, keep `E:/...` for native arguments.
- `sdkmanager.bat` and `avdmanager.bat` need `cmd /c`; bare names fail in git-bash.
- `avdmanager` rejects `--sdk_root`; use the environment variables instead.
- Quoting the system-image package path in the `cmd /c` string can truncate it. Pass the package unquoted inside the quoted cmd string.
- `adb remount` is not a reliable system-write path on a Google APIs image. Treat it as unavailable for CA installation.
- A headless emulator can take 60-90 seconds to reach `sys.boot_completed=1`. Poll the property; an `offline` state is normal during early boot.
- Kill the emulator with `adb emu kill` after verification to free RAM on a 16 GB host.
