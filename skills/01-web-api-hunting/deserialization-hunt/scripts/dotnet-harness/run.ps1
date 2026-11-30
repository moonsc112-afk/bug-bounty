# Local .NET Framework deserialization lab. Windows only, uses csc.exe.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$csc = "C:\\Windows\\Microsoft.NET\\Framework64\\v4.0.30319\\csc.exe"
if (!(Test-Path $csc)) { throw "csc.exe not found at $csc" }

& $csc /nologo /out:Make.exe Make.cs Payload.cs
& $csc /nologo /out:Vuln.exe Vuln.cs Payload.cs

Remove-Item payload.bin, marker.txt -ErrorAction SilentlyContinue
& .\Make.exe payload.bin

$bytes = [IO.File]::ReadAllBytes("payload.bin")
$head = ($bytes[0..7] | ForEach-Object { $_.ToString("x2") }) -join ""
"    header $head"

& .\Vuln.exe payload.bin
Start-Sleep -Seconds 1

if (Test-Path marker.txt) {
    "[ok] marker: " + (Get-Content marker.txt)
} else {
    throw "marker not created"
}
