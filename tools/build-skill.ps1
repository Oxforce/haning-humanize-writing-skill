[CmdletBinding()]
param(
    [Parameter()]
    [string]$OutputPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$skillName = "haning-humanize-writing"
$root = Split-Path -Parent $PSScriptRoot
if ([string]::IsNullOrWhiteSpace($OutputPath)) {
    $OutputPath = Join-Path $root "$skillName.skill"
}
elseif (-not [System.IO.Path]::IsPathRooted($OutputPath)) {
    $OutputPath = Join-Path $root $OutputPath
}
$OutputPath = [System.IO.Path]::GetFullPath($OutputPath)

if ([System.IO.Path]::GetExtension($OutputPath) -ne ".skill") {
    throw "输出文件必须使用 .skill 扩展名：$OutputPath"
}

$runtimeFiles = @(
    "SKILL.md",
    "config.example.md",
    "LICENSE",
    "NOTICE.md",
    "agents\openai.yaml",
    "references\指纹清单.md",
    "references\改写手法.md",
    "scripts\check.py",
    "scripts\voiceprint.py"
)

foreach ($relativePath in $runtimeFiles) {
    if (-not (Test-Path -LiteralPath (Join-Path $root $relativePath) -PathType Leaf)) {
        throw "运行时源文件缺失：$relativePath"
    }
}

$temporaryArchive = "$OutputPath.tmp.zip"

try {
    if (Test-Path -LiteralPath $temporaryArchive) {
        Remove-Item -LiteralPath $temporaryArchive -Force
    }
    Add-Type -AssemblyName System.IO.Compression
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive = [System.IO.Compression.ZipFile]::Open(
        $temporaryArchive,
        [System.IO.Compression.ZipArchiveMode]::Create
    )
    try {
        foreach ($relativePath in $runtimeFiles) {
            $sourcePath = Join-Path $root $relativePath
            $entryName = "$skillName/" + ($relativePath -replace "\\", "/")
            [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
                $archive,
                $sourcePath,
                $entryName,
                [System.IO.Compression.CompressionLevel]::Optimal
            ) | Out-Null
        }
    }
    finally {
        $archive.Dispose()
    }

    $outputParent = Split-Path -Parent $OutputPath
    New-Item -ItemType Directory -Path $outputParent -Force | Out-Null
    Move-Item -LiteralPath $temporaryArchive -Destination $OutputPath -Force
}
finally {
    if (Test-Path -LiteralPath $temporaryArchive) {
        Remove-Item -LiteralPath $temporaryArchive -Force
    }
}

Write-Host "已生成运行时包：$OutputPath"
Write-Host "包内仅含 SKILL.md、agents、references、scripts、配置模板与许可文件。"
