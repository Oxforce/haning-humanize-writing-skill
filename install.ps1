[CmdletBinding()]
param(
    [Parameter()]
    [string]$DestinationRoot
)

# 安装 haning-humanize-writing 到 Claude Code skills 目录。
# 默认目标：$env:USERPROFILE\.claude\skills\haning-humanize-writing
# 测试或自定义安装：powershell -File install.ps1 -DestinationRoot <skills父目录>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$skillName = "haning-humanize-writing"
$sourceRoot = $PSScriptRoot

if ([string]::IsNullOrWhiteSpace($DestinationRoot)) {
    if ([string]::IsNullOrWhiteSpace($env:USERPROFILE)) {
        throw "USERPROFILE 为空，无法确定安装目录。请使用 -DestinationRoot。"
    }
    $DestinationRoot = Join-Path $env:USERPROFILE ".claude\skills"
}

$DestinationRoot = [System.IO.Path]::GetFullPath($DestinationRoot)
$destination = Join-Path $DestinationRoot $skillName
$parent = Split-Path -Parent $destination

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
    $sourcePath = Join-Path $sourceRoot $relativePath
    if (-not (Test-Path -LiteralPath $sourcePath -PathType Leaf)) {
        throw "安装源缺少必要文件：$relativePath"
    }
}

New-Item -ItemType Directory -Path $parent -Force | Out-Null
$nonce = [guid]::NewGuid().ToString("N")
$stage = Join-Path $parent (".{0}.install-{1}" -f $skillName, $nonce)
$backup = Join-Path $parent (".{0}.backup-{1}" -f $skillName, $nonce)
$hadOld = Test-Path -LiteralPath $destination
$movedOld = $false
$installedNew = $false

try {
    New-Item -ItemType Directory -Path $stage -Force | Out-Null

    foreach ($relativePath in $runtimeFiles) {
        $sourcePath = Join-Path $sourceRoot $relativePath
        $stagePath = Join-Path $stage $relativePath
        $stageParent = Split-Path -Parent $stagePath
        New-Item -ItemType Directory -Path $stageParent -Force | Out-Null
        Copy-Item -LiteralPath $sourcePath -Destination $stagePath -Force
    }

    # 优先保留已安装配置；其次复制源目录中显式存在的 config.md。
    $installedConfig = Join-Path $destination "config.md"
    $sourceConfig = Join-Path $sourceRoot "config.md"
    $stageConfig = Join-Path $stage "config.md"
    if (Test-Path -LiteralPath $installedConfig -PathType Leaf) {
        Copy-Item -LiteralPath $installedConfig -Destination $stageConfig -Force
    }
    elseif (Test-Path -LiteralPath $sourceConfig -PathType Leaf) {
        Copy-Item -LiteralPath $sourceConfig -Destination $stageConfig -Force
    }

    foreach ($relativePath in $runtimeFiles) {
        if (-not (Test-Path -LiteralPath (Join-Path $stage $relativePath) -PathType Leaf)) {
            throw "安装暂存校验失败：$relativePath"
        }
    }

    if ($hadOld) {
        Move-Item -LiteralPath $destination -Destination $backup
        $movedOld = $true
    }
    Move-Item -LiteralPath $stage -Destination $destination
    $installedNew = $true

    foreach ($relativePath in $runtimeFiles) {
        if (-not (Test-Path -LiteralPath (Join-Path $destination $relativePath) -PathType Leaf)) {
            throw "安装结果校验失败：$relativePath"
        }
    }

    if ($movedOld -and (Test-Path -LiteralPath $backup)) {
        Remove-Item -LiteralPath $backup -Recurse -Force
        $movedOld = $false
    }
}
catch {
    if (Test-Path -LiteralPath $stage) {
        Remove-Item -LiteralPath $stage -Recurse -Force
    }
    if ($installedNew -and (Test-Path -LiteralPath $destination)) {
        Remove-Item -LiteralPath $destination -Recurse -Force
        $installedNew = $false
    }
    if ($movedOld -and (Test-Path -LiteralPath $backup)) {
        Move-Item -LiteralPath $backup -Destination $destination
        $movedOld = $false
    }
    throw
}

Write-Host "已安装/更新并校验：$destination"
Write-Host "config.md 已保留；安装内容不包含 __pycache__ 或测试文件。"
