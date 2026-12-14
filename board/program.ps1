# Use an existing Windows openFPGALoader installation and the WinUSB driver.
param([string]$Loader, [switch]$Benchmark)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..").Path
if (!$Loader) {
    $local = Join-Path $root '..\tmp\fpga-tools\openFPGALoader.exe'
    if (Test-Path $local) { $Loader = $local }
    else { $Loader = (Get-Command openFPGALoader.exe).Source }
}
$Loader = (Resolve-Path -LiteralPath $Loader).Path
Push-Location $root
try {
    $hash = (Get-FileHash firmware\digit.svf -Algorithm SHA256).Hash
    if ($hash -ne ((Get-Content results\svf.sha256 -Raw) -split '\s+')[0]) {throw 'SVF checksum mismatch'}
    $chain = & $Loader -c usb-blaster --detect -v
    $chain
    if ($LASTEXITCODE -ne 0 -or ($chain -join ' ') -notmatch '20f10dd|EP4CE6') {
        throw 'Expected EP4CE6 not detected. Verify USB-Blaster (09FB:6001), WinUSB and J1.'
    }
    & $Loader -c usb-blaster -m firmware/digit.svf
    if ($LASTEXITCODE -ne 0) {throw 'SRAM load failed'}
    Start-Sleep -Milliseconds 500
    if ($Benchmark) {
        python bench_board.py
        if ($LASTEXITCODE -ne 0) {throw 'Hardware test failed'}
    }
    python demo.py "Сколько ног у паука?"
    if ($LASTEXITCODE -ne 0) {throw 'No UART response'}
} finally { Pop-Location }
