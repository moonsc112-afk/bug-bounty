#!/usr/bin/env python3
"""Deteksi artefak Sandboxie dari dalam proses berjalan.

Bisa dijalankan biasa (baseline host) atau di dalam box lewat:
    Start.exe /box:<Box> python.exe sbie_detect.py --json

Tidak butuh paket pihak ketiga, cuma ctypes.
"""

import argparse
import ctypes
import ctypes.wintypes as w
import json
import os
import sys

ntdll = ctypes.WinDLL("ntdll", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)

NT_SUCCESS = lambda s: s >= 0
ERROR_ALREADY_EXISTS = 183
ERROR_INSUFFICIENT_BUFFER = 122
APPMODEL_ERROR_NO_PACKAGE = 15700


class UNICODE_STRING(ctypes.Structure):
    _fields_ = [
        ("Length", w.WORD),
        ("MaximumLength", w.WORD),
        ("Buffer", ctypes.c_void_p),
    ]


class OBJECT_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("Length", w.ULONG),
        ("RootDirectory", w.HANDLE),
        ("ObjectName", ctypes.POINTER(UNICODE_STRING)),
        ("Attributes", w.ULONG),
        ("SecurityDescriptor", ctypes.c_void_p),
        ("SecurityQualityOfService", ctypes.c_void_p),
    ]


class PROCESS_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("ExitStatus", ctypes.c_long),
        ("PebBaseAddress", ctypes.c_void_p),
        ("AffinityMask", ctypes.c_size_t),
        ("BasePriority", ctypes.c_long),
        ("UniqueProcessId", ctypes.c_size_t),
        ("InheritedFromUniqueProcessId", ctypes.c_size_t),
    ]


class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", w.DWORD),
        ("PartitionId", w.WORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", w.DWORD),
        ("Protect", w.DWORD),
        ("Type", w.DWORD),
    ]


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", w.DWORD),
        ("cntUsage", w.DWORD),
        ("th32ProcessID", w.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", w.DWORD),
        ("cntThreads", w.DWORD),
        ("th32ParentProcessID", w.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", w.DWORD),
        ("szExeFile", w.WCHAR * 260),
    ]


ntdll.NtQueryInformationProcess.argtypes = [
    w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.POINTER(w.ULONG)
]
ntdll.NtQueryInformationProcess.restype = ctypes.c_long
ntdll.NtQueryVirtualMemory.argtypes = [
    w.HANDLE, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p,
    ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t),
]
ntdll.NtQueryVirtualMemory.restype = ctypes.c_long
ntdll.NtOpenDirectoryObject.argtypes = [
    ctypes.POINTER(w.HANDLE), ctypes.c_ulong, ctypes.POINTER(OBJECT_ATTRIBUTES)
]
ntdll.NtOpenDirectoryObject.restype = ctypes.c_long
ntdll.NtQueryDirectoryObject.argtypes = [
    w.HANDLE, ctypes.c_void_p, w.ULONG, w.BOOLEAN, w.BOOLEAN,
    ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(w.ULONG),
]
ntdll.NtQueryDirectoryObject.restype = ctypes.c_long
ntdll.NtClose.argtypes = [w.HANDLE]

kernel32.ReadProcessMemory.argtypes = [
    w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t),
]
kernel32.VirtualQueryEx.argtypes = [
    w.HANDLE, ctypes.c_void_p, ctypes.POINTER(MEMORY_BASIC_INFORMATION), ctypes.c_size_t
]
kernel32.VirtualQueryEx.restype = ctypes.c_size_t
kernel32.GetModuleHandleW.argtypes = [w.LPCWSTR]
kernel32.GetModuleHandleW.restype = w.HMODULE
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, w.BOOL, w.LPCWSTR]
kernel32.CreateMutexW.restype = w.HANDLE
kernel32.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = w.HANDLE
kernel32.Process32FirstW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32FirstW.restype = w.BOOL
kernel32.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.restype = w.BOOL
kernel32.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
kernel32.GetCurrentProcess.restype = w.HANDLE

advapi32.RegOpenKeyExW.argtypes = [
    ctypes.c_void_p, w.LPCWSTR, w.DWORD, w.DWORD, ctypes.POINTER(w.HKEY)
]
advapi32.RegQueryValueExW.argtypes = [
    w.HKEY, w.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(w.DWORD),
    ctypes.c_void_p, ctypes.POINTER(w.DWORD),
]
advapi32.RegCloseKey.argtypes = [w.HKEY]
advapi32.GetTokenInformation.argtypes = [
    w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD)
]
advapi32.GetTokenInformation.restype = w.BOOL

HKEY_LOCAL_MACHINE = ctypes.c_void_p(0x80000002)
HKEY_CURRENT_USER = ctypes.c_void_p(0x80000001)
KEY_READ = 0x20019

SBIE_PROCESS_NAMES = {
    "sbiesvc.exe", "sandboxierpcss.exe", "sandboxiebits.exe",
    "sandboxiecrypto.exe", "sandboxiedcomlaunch.exe", "sandboxiewuau.exe",
    "sbiectrl.exe", "sandman.exe",
}
SBIE_NAMES = ("sbie", "sandboxie")


def read_mem(handle, address, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if not kernel32.ReadProcessMemory(handle, address, buf, size, ctypes.byref(got)):
        return None
    return buf.raw[: got.value]


def read_ptr(handle, address):
    raw = read_mem(handle, address, 8)
    return struct_unpack_u64(raw) if raw and len(raw) == 8 else 0


def struct_unpack_u64(raw):
    return int.from_bytes(raw, "little", signed=False)


def read_u16(handle, address):
    raw = read_mem(handle, address, 2)
    return int.from_bytes(raw, "little") if raw and len(raw) == 2 else 0


def read_unicode(handle, address):
    length = read_u16(handle, address)
    ptr = read_ptr(handle, address + 8)
    if not ptr or length == 0 or length > 4096:
        return ""
    raw = read_mem(handle, ptr, length)
    return raw.decode("utf-16-le", errors="replace") if raw else ""


def peb_address(handle):
    pbi = PROCESS_BASIC_INFORMATION()
    status = ntdll.NtQueryInformationProcess(
        handle, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None
    )
    return pbi.PebBaseAddress if NT_SUCCESS(status) else None


def walk_loader_list(handle, head, link_offset, limit=1024):
    names = []
    seen = set()
    start = read_ptr(handle, head)
    cur = start
    for _ in range(limit):
        if not cur or cur in seen:
            break
        seen.add(cur)
        base = cur - link_offset
        name = read_unicode(handle, base + 0x58)
        if name:
            names.append((name, read_ptr(handle, base + 0x30)))
        cur = read_ptr(handle, cur)
        if cur == start:
            break
    return names


def peb_modules(handle):
    peb = peb_address(handle)
    if not peb:
        return {}
    ldr = read_ptr(handle, peb + 0x18)
    if not ldr:
        return {}
    result = {
        "InLoadOrder": walk_loader_list(handle, ldr + 0x10, 0x00),
        "InMemoryOrder": walk_loader_list(handle, ldr + 0x20, 0x10),
        "InInitOrder": walk_loader_list(handle, ldr + 0x30, 0x20),
        "HashLinks": [],
    }
    if result["InLoadOrder"]:
        head = read_ptr(handle, ldr + 0x10)
        if head:
            result["HashLinks"] = walk_loader_list(handle, head + 0x70, 0x70)
    return result


def mapped_image_paths(handle):
    info = MEMORY_BASIC_INFORMATION()
    address = 0
    paths = []
    max_address = 0x7FFFFFFEFFFF
    buf = ctypes.create_string_buffer(4096)
    for _ in range(20000):
        got = kernel32.VirtualQueryEx(
            handle, ctypes.c_void_p(address), ctypes.byref(info), ctypes.sizeof(info)
        )
        if not got:
            break
        base = info.BaseAddress or 0
        size = info.RegionSize or got
        if info.State == 0x1000 and info.Type == 0x01000000:
            ctypes.memset(buf, 0, 4096)
            ret = ctypes.c_size_t(0)
            status = ntdll.NtQueryVirtualMemory(
                handle, ctypes.c_void_p(base), 2, buf, 4096, ctypes.byref(ret)
            )
            if NT_SUCCESS(status):
                us = ctypes.cast(buf, ctypes.POINTER(UNICODE_STRING)).contents
                if us.Buffer and us.Length:
                    paths.append(ctypes.wstring_at(us.Buffer, us.Length // 2))
        address = base + size
        if address >= max_address:
            break
    return paths


def directory_has_sbie(name):
    us = UNICODE_STRING()
    buf = ctypes.create_unicode_buffer(name)
    us.Buffer = ctypes.cast(buf, ctypes.c_void_p)
    us.Length = len(name) * 2
    us.MaximumLength = us.Length + 2
    oa = OBJECT_ATTRIBUTES()
    oa.Length = ctypes.sizeof(OBJECT_ATTRIBUTES)
    oa.ObjectName = ctypes.pointer(us)
    handle = w.HANDLE()
    status = ntdll.NtOpenDirectoryObject(
        ctypes.byref(handle), 0x0001, ctypes.byref(oa)
    )
    if not NT_SUCCESS(status):
        return False, f"open failed NTSTATUS=0x{status & 0xffffffff:08x}"
    found = []
    out = ctypes.create_string_buffer(8192)
    ctx = ctypes.c_ulong(0)
    returned = w.ULONG(0)
    status = ntdll.NtQueryDirectoryObject(
        handle, out, 8192, False, True, ctypes.byref(ctx), ctypes.byref(returned)
    )
    if NT_SUCCESS(status):
        off = 0
        while off + 32 <= len(out):
            name_us = ctypes.cast(ctypes.byref(out, off), ctypes.POINTER(UNICODE_STRING)).contents
            if not name_us.Buffer or name_us.Length == 0 or name_us.Length > 512:
                break
            entry = ctypes.wstring_at(name_us.Buffer, name_us.Length // 2)
            if any(entry.lower().startswith(p) for p in SBIE_NAMES):
                found.append(entry)
            off += 32
    ntdll.NtClose(handle)
    return bool(found), ", ".join(found) if found else "no Sbie* entries"


def reg_value(root, path, name):
    handle = w.HKEY()
    if advapi32.RegOpenKeyExW(root, path, 0, KEY_READ, ctypes.byref(handle)) != 0:
        return None
    size = w.DWORD(0)
    advapi32.RegQueryValueExW(handle, name, None, None, None, ctypes.byref(size))
    buf = ctypes.create_unicode_buffer(max(2, size.value // 2 + 2))
    size2 = w.DWORD(size.value)
    rc = advapi32.RegQueryValueExW(handle, name, None, None, buf, ctypes.byref(size2))
    advapi32.RegCloseKey(handle)
    return buf.value if rc == 0 else None


def process_names():
    snap = kernel32.CreateToolhelp32Snapshot(2, 0)
    names = []
    if snap == -1:
        return names
    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(entry)
    if kernel32.Process32FirstW(snap, ctypes.byref(entry)):
        while True:
            names.append(entry.szExeFile)
            if not kernel32.Process32NextW(snap, ctypes.byref(entry)):
                break
    kernel32.CloseHandle(snap)
    return names


def is_app_container():
    token = w.HANDLE()
    if not kernel32.OpenProcessToken(kernel32.GetCurrentProcess(), 0x0008, ctypes.byref(token)):
        return None
    val = ctypes.c_int(0)
    ret = w.DWORD(0)
    ok = advapi32.GetTokenInformation(token, 29, ctypes.byref(val), 4, ctypes.byref(ret))
    kernel32.CloseHandle(token)
    return bool(val.value) if ok else None


def package_identity():
    try:
        fn = None
        for dll in ("kernel32.dll", "C:\\Windows\\System32\\appmodel.dll"):
            try:
                candidate = ctypes.WinDLL(dll)
                fn = candidate.GetCurrentPackageFullName
                break
            except Exception:
                continue
        if fn is None:
            return "unavailable"
        fn.argtypes = [ctypes.POINTER(w.UINT), ctypes.c_void_p]
        fn.restype = ctypes.c_long
        length = w.UINT(0)
        rc = fn(ctypes.byref(length), None)
        if rc == ERROR_INSUFFICIENT_BUFFER:
            return "packaged"
        if rc == APPMODEL_ERROR_NO_PACKAGE:
            return "standalone"
        return f"error:{rc}"
    except Exception as exc:
        return f"unavailable:{exc}"


def run_checks():
    results = []

    def add(cid, category, detected, detail, scope="host"):
        results.append({
            "id": cid,
            "category": category,
            "scope": scope,
            "detected": bool(detected) if detected is not None else None,
            "detail": detail,
        })

    handle = kernel32.GetCurrentProcess()

    add("package_identity", "identity", package_identity() == "packaged", package_identity(), scope="identity")
    ac = is_app_container()
    add("appcontainer_token", "identity", ac, f"TokenIsAppContainer={ac}", scope="identity")

    mods = peb_modules(handle)
    for list_name, entries in mods.items():
        hits = [n for n, _ in entries if any(p in n.lower() for p in SBIE_NAMES)]
        add(
            f"peb_{list_name}", "module", bool(hits),
            ", ".join(hits) if hits else f"{len(entries)} modules, no Sbie*",
            scope="process",
        )

    gmh = kernel32.GetModuleHandleW("SbieDll.dll")
    add("getmodulehandle", "module", bool(gmh), f"handle={gmh if gmh else 'None'}", scope="process")

    paths = mapped_image_paths(handle)
    hits = [p for p in paths if any(s in p.lower() for s in SBIE_NAMES)]
    add(
        "mapped_image_paths", "module", bool(hits),
        ", ".join(hits[:5]) if hits else f"{len(paths)} image regions, no Sbie*",
        scope="process",
    )

    for mutex in ("Sandboxie_SingleInstanceMutex_Control", "SBIE_BOXED_ServiceInitComplete_Mutex1"):
        ctypes.set_last_error(0)
        mh = kernel32.CreateMutexW(None, False, mutex)
        err = ctypes.get_last_error()
        if mh:
            kernel32.CloseHandle(mh)
        add(f"mutex_{mutex}", "mutex", err == ERROR_ALREADY_EXISTS, f"GetLastError={err}")

    for objname in ("\\RPC Control", "\\"):
        found, detail = directory_has_sbie(objname)
        add(f"objdir_{objname}", "object", found, detail)

    procs = process_names()
    hits = [p for p in procs if p.lower() in SBIE_PROCESS_NAMES]
    add(
        "process_list", "process", bool(hits),
        ", ".join(sorted(set(hits))) if hits else f"{len(procs)} processes, no Sbie*",
    )

    for cid, path in (
        ("file_sandbox_root", "C:\\Sandbox"),
        ("file_sbie_ini", "C:\\Windows\\Sandboxie.ini"),
        ("file_sbiedll_system32", "C:\\Windows\\System32\\SbieDll.dll"),
    ):
        exists = os.path.exists(path)
        add(cid, "file", exists, path if exists else "absent")

    own = sys.executable.lower()
    add("own_path_in_box", "file", "\\sandbox\\" in own, own, scope="process")

    reg_checks = [
        ("reg_schiedrv_service", HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\SbieDrv", "ImagePath"),
        ("reg_sandboxie_hklm", HKEY_LOCAL_MACHINE, r"SOFTWARE\Sandboxie", None),
        ("reg_sandboxie_hkcu", HKEY_CURRENT_USER, r"SOFTWARE\Sandboxie", None),
    ]
    for cid, root, path, name in reg_checks:
        if name:
            val = reg_value(root, path, name)
            add(cid, "registry", val is not None, val or "absent")
        else:
            probe = w.HKEY()
            rc = advapi32.RegOpenKeyExW(root, path, 0, KEY_READ, ctypes.byref(probe))
            if rc == 0:
                advapi32.RegCloseKey(probe)
            add(cid, "registry", rc == 0, "present" if rc == 0 else "absent")

    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true", help="output JSON")
    parser.add_argument("--all", action="store_true", help="tampilkan semua check")
    parser.add_argument("--out", help="tulis laporan juga ke file ini")
    args = parser.parse_args()

    results = run_checks()
    injected = [r for r in results if r["scope"] == "process" and r["detected"]]
    host_hits = [r for r in results if r["scope"] == "host" and r["detected"]]
    verdict = "sandboxed" if injected else "standalone (no process-local injection)"

    if args.json:
        lines = [json.dumps({
            "verdict": verdict,
            "injected_process_signals": len(injected),
            "host_artifacts_visible": len(host_hits),
            "checks": results,
        }, indent=2)]
    else:
        lines = [
            f"Verdict: {verdict}",
            f"Process-local injection signals: {len(injected)}",
            f"Host artifacts visible: {len(host_hits)}",
        ]
        for r in results:
            if args.all or r["detected"]:
                mark = "HIT " if r["detected"] else "ok  "
                lines.append(f"{mark}[{r['scope']:<7}/{r['category']:<8}] {r['id']}: {r['detail']}")
    report = "\n".join(lines)
    print(report)
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(report + "\n")
        except OSError as exc:
            print(f"failed to write {args.out}: {exc}", file=sys.stderr)
    return 1 if injected else 0


if __name__ == "__main__":
    sys.exit(main())
