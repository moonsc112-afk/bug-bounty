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

## Manual interaction on a headless AVD

A GUI emulator started from the agent shell can fail with `UpdateLayeredWindowIndirect`. Keep the AVD headless and mirror it with scrcpy when the user must log in or tap through onboarding:

```bash
curl -L -o scrcpy.zip "https://github.com/Genymobile/scrcpy/releases/download/v3.3.4/scrcpy-win64-v3.3.4.zip"
unzip -q scrcpy.zip -d E:/tools/scrcpy
E:/tools/scrcpy/scrcpy-win64-v3.3.4/scrcpy.exe -s emulator-5554 --max-size 720
```

The scrcpy window lets the user type their own credentials and OTP; the agent must not type or store them. This is the manual-login path for a headless AVD.

### Scripted navigation to the login screen

When the user is not available to tap through onboarding, drive the headless AVD with UIAutomator bounds and screenshots. Never type credentials or OTP; use this only to reach the point where the user takes over.

```bash
adb shell uiautomator dump /sdcard/window.xml
adb pull /sdcard/window.xml ./window.xml
grep -oE '<node[^>]*text="[^"]+"[^>]*>' window.xml
adb shell input tap <x> <y>
adb exec-out screencap -p > screen.png
```

- A `text` node is often not clickable; tap the parent row bounds, not the label bounds.
- Take a screenshot and inspect it before guessing coordinates; onboarding layouts differ by locale and app version.
- If a system `CredentialSelectorActivity` ("Sign in another way") blocks the app's own phone/email flow, press BACK and use the app's login entry point instead.
- A `System UI isn't responding` dialog on a headless emulator is host load, not a target crash; dismiss it with Wait and continue.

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

Frida 17's CLI removed `--no-pause`; attach with `frida -U -p <pid> -l script.js`. If attach fails with `unable to access process`, confirm `adb root` and restart frida-server after it, then retry.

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
