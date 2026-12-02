param(
    [switch]$RebuildSubjects
)

$ErrorActionPreference = "Stop"

function main() {
    $root = Split-Path -Parent $MyInvocation.MyCommand.Path
    Push-Location $root
    try {
        if ($RebuildSubjects) {
            if (-not (Get-Command g++ -ErrorAction SilentlyContinue)) {
                Write-Error "g++ not found in PATH; cannot rebuild native benchmark subjects"
                return 1
            }
            Write-Host "Rebuilding native benchmark subjects..."
            & g++ -O2 -static ".\AutoGpuAffinity\subjects\d3d9_benchmark.cpp" -o ".\AutoGpuAffinity\bin\D3D9-benchmark.exe" -ld3d9 -lgdi32 -luser32
            if ($LASTEXITCODE -ne 0) { throw "Failed to build D3D9-benchmark.exe" }
            & g++ -O2 -static ".\AutoGpuAffinity\subjects\d3d11_benchmark.cpp" -o ".\AutoGpuAffinity\bin\D3D11-benchmark.exe" -ld3d11 -ldxgi -lgdi32 -luser32 -luuid
            if ($LASTEXITCODE -ne 0) { throw "Failed to build D3D11-benchmark.exe" }
            & g++ -O2 -static ".\AutoGpuAffinity\subjects\vulkan_benchmark.cpp" -o ".\AutoGpuAffinity\bin\Vulkan-benchmark.exe" -lgdi32 -luser32
            if ($LASTEXITCODE -ne 0) { throw "Failed to build Vulkan-benchmark.exe" }
        }

        if (-not (Get-Command pyinstaller -ErrorAction SilentlyContinue)) {
            $pyInstallerCheck = & python -m PyInstaller --version 2>$null
            if ($LASTEXITCODE -ne 0) {
                Write-Error "PyInstaller is not installed. Run: python -m pip install pyinstaller"
                return 1
            }
            $useModule = $true
        } else {
            $useModule = $false
        }

        if (Test-Path ".\build\") {
            Remove-Item -Path ".\build\" -Recurse -Force
        }

        New-Item -ItemType Directory -Path ".\build\AutoGpuAffinity\" -Force | Out-Null
        New-Item -ItemType Directory -Path ".\build\pyinstaller\" -Force | Out-Null

        $entryPoint = (Resolve-Path ".\AutoGpuAffinity\main.py").Path
        $srcDir = (Resolve-Path ".\AutoGpuAffinity").Path

        Push-Location ".\build\pyinstaller\"
        try {
            $piArgs = @($entryPoint, "--onefile", "--name", "AutoGpuAffinity", "--paths", $srcDir)
            if ($useModule) {
                & python -m PyInstaller @piArgs
            } else {
                & pyinstaller @piArgs
            }
            if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }
        } finally {
            Pop-Location
        }

        Copy-Item ".\build\pyinstaller\dist\AutoGpuAffinity.exe" ".\build\AutoGpuAffinity\" -Force
        Copy-Item ".\AutoGpuAffinity\bin\" ".\build\AutoGpuAffinity\" -Recurse -Force
        Copy-Item ".\AutoGpuAffinity\config.ini" ".\build\AutoGpuAffinity\" -Force

        Write-Host "Build complete: .\build\AutoGpuAffinity\"
        return 0
    } finally {
        Pop-Location
    }
}

$_exitCode = main
exit $_exitCode
