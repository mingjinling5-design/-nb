$ErrorActionPreference = "Stop"

$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$output = Join-Path $baseDir "Modex-MH-Agent-portable-20260628.zip"
$expectedHash = "2BC8CADDB13E1337417698C4292BA55857782ECA8781CB13A9FC4A0D9025B32B"

$expectedNames = @(1..26 | ForEach-Object { "Modex-MH-Agent-portable-20260628.zip.part-{0:D3}" -f $_ })
$parts = @(Get-ChildItem -LiteralPath $baseDir -Filter "Modex-MH-Agent-portable-20260628.zip.part-*" -Force |
    Sort-Object Name)
$names = @($parts.Name)
$missing = @($expectedNames | Where-Object { $names -notcontains $_ })
if ($missing.Count -gt 0) {
    throw "Missing archive parts: $($missing -join ', ')"
}
$extra = @($names | Where-Object { $expectedNames -notcontains $_ })
if ($extra.Count -gt 0) {
    throw "Unexpected archive parts: $($extra -join ', ')"
}
if (@($parts | Where-Object { $_ -isnot [System.IO.FileInfo] }).Count -gt 0) {
    throw "Archive parts must be files."
}

$temporaryOutput = "$output.$([Guid]::NewGuid().ToString('N')).tmp"
$temporaryCreated = $false
try {
    $outStream = [System.IO.File]::Open($temporaryOutput, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write)
    $temporaryCreated = $true
    try {
        foreach ($part in $parts) {
            Write-Host "Merging $($part.Name)"
            $inStream = [System.IO.File]::OpenRead($part.FullName)
            try {
                $inStream.CopyTo($outStream)
            } finally {
                $inStream.Dispose()
            }
        }
    } finally {
        $outStream.Dispose()
    }

    $actualHash = (Get-FileHash -LiteralPath $temporaryOutput -Algorithm SHA256).Hash
    if ($actualHash -ne $expectedHash) {
        throw "SHA256 check failed. Actual: $actualHash"
    }
    if (Test-Path -LiteralPath $output) {
        [System.IO.File]::Replace($temporaryOutput, $output, [NullString]::Value)
    } else {
        [System.IO.File]::Move($temporaryOutput, $output)
    }
} finally {
    if ($temporaryCreated -and (Test-Path -LiteralPath $temporaryOutput)) {
        Remove-Item -LiteralPath $temporaryOutput -Force
    }
}

Write-Host ""
Write-Host "Rebuild complete: $output"
Write-Host "SHA256 OK: $actualHash"
