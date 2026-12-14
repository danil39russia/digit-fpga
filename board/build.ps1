# Build in an ASCII-only location for Quartus on Windows.
param([string]$Bin, [switch]$Program)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..").Path
if (!$Bin) {
    $cmd = Get-Command quartus_sh.exe -ErrorAction SilentlyContinue
    if ($cmd) { $Bin = Split-Path $cmd.Source }
    else {
        $exe = Get-Item -Path 'C:\intelFPGA_lite\*\quartus\bin64\quartus_sh.exe','C:\altera_lite\*\quartus\bin64\quartus_sh.exe','C:\altera\*\quartus\bin64\quartus_sh.exe','C:\altera_lite\*\quartus\bin\quartus_sh.exe' -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
        if (!$exe) { throw 'Set -Bin to the Quartus bin64 directory.' }
        $Bin = $exe.DirectoryName
    }
}
$work = Join-Path $env:TEMP ('digit_' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force $work,"$work\board","$work\rtl","$root\firmware" | Out-Null
Copy-Item "$root\digit.qsf","$root\digit.qpf" $work
Copy-Item "$root\board\timing.sdc" "$work\board"
Copy-Item "$root\rtl\*.v","$root\rtl\weights.hex" "$work\rtl"
Push-Location $work
try {
    & "$Bin\quartus_sh.exe" --flow compile digit
    if ($LASTEXITCODE) {throw "Quartus compilation failed. Work directory $work"}
    & "$Bin\quartus_cpf.exe" -c -q 12.0MHz -g 3.3 -n p output_files/digit.sof output_files/digit.svf
    if ($LASTEXITCODE) {throw 'SOF to SVF conversion failed'}
    Copy-Item 'output_files\digit.sof','output_files\digit.svf' "$root\firmware"
    Copy-Item 'output_files\digit.*.summary' "$root\results"
    $hash = (Get-FileHash 'output_files\digit.svf' -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  firmware/digit.svf" | Set-Content -Encoding ascii "$root\results\svf.sha256"
    $sofHash = (Get-FileHash 'output_files\digit.sof' -Algorithm SHA256).Hash.ToLowerInvariant()
    @("$sofHash  firmware/digit.sof","$hash  firmware/digit.svf") | Set-Content -Encoding ascii "$root\results\firmware.sha256"
    if ($Program) {
        $chain = & "$Bin\jtagconfig.exe"
        $chain
        if (($chain -join ' ') -notmatch '020F10DD') { throw 'Expected EP4CE6 missing from JTAG chain.' }
        & "$Bin\quartus_pgm.exe" -m JTAG -o 'p;output_files/digit.sof@1'
        if ($LASTEXITCODE) {throw 'Failed to load SRAM'}
    }
} finally { Pop-Location }
