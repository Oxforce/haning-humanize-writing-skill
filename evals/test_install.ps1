Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$skillName = "haning-humanize-writing"
$testRoot = Join-Path $root (".install-test-{0}" -f [guid]::NewGuid().ToString("N"))
$expectedPrefix = Join-Path $root ".install-test-"

if (-not $testRoot.StartsWith($expectedPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "不安全的测试目录：$testRoot"
}

try {
    New-Item -ItemType Directory -Path $testRoot -Force | Out-Null
    $skillsRoot = Join-Path $testRoot "skills"

    & (Join-Path $root "install.ps1") -DestinationRoot $skillsRoot
    $installed = Join-Path $skillsRoot $skillName
    if (-not (Test-Path -LiteralPath (Join-Path $installed "SKILL.md") -PathType Leaf)) {
        throw "首次安装缺少 SKILL.md"
    }
    if (-not (Test-Path -LiteralPath (Join-Path $installed "NOTICE.md") -PathType Leaf)) {
        throw "首次安装缺少 NOTICE.md"
    }
    if ((Test-Path -LiteralPath (Join-Path $installed "README.md")) -or
        (Test-Path -LiteralPath (Join-Path $installed "CHANGELOG.md"))) {
        throw "安装目录混入仓库级 README/CHANGELOG"
    }
    $junk = Get-ChildItem -LiteralPath $installed -Recurse -Force |
        Where-Object { $_.Name -eq "__pycache__" -or $_.Extension -eq ".pyc" }
    if ($junk) {
        throw "安装结果含 Python 缓存：$($junk.FullName -join ', ')"
    }

    $configPath = Join-Path $installed "config.md"
    $configValue = "# local-only`n- token: keep-me"
    Set-Content -LiteralPath $configPath -Value $configValue -Encoding UTF8 -NoNewline
    & (Join-Path $root "install.ps1") -DestinationRoot $skillsRoot
    $actualConfig = Get-Content -LiteralPath $configPath -Raw -Encoding UTF8
    if ($actualConfig -ne $configValue) {
        throw "升级未保留 config.md"
    }

    # 故障注入：把 DestinationRoot 指向普通文件，必须非零退出且不得打印成功。
    $blockedRoot = Join-Path $testRoot "blocked-root"
    Set-Content -LiteralPath $blockedRoot -Value "not-a-directory" -Encoding UTF8
    $savedErrorActionPreference = $ErrorActionPreference
    try {
        # 这里预期子进程失败；先收集退出码和输出，再恢复 fail-fast。
        $ErrorActionPreference = "Continue"
        $output = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root "install.ps1") `
            -DestinationRoot $blockedRoot 2>&1
        $exitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $savedErrorActionPreference
    }
    if ($exitCode -eq 0) {
        throw "故障注入仍返回退出码 0"
    }
    if (($output | Out-String) -match "已安装/更新并校验") {
        throw "故障注入仍打印成功消息"
    }

    Write-Host "PASS installer: fresh install / config preserve / no cache / fail closed"
    # 故障注入的子进程按预期返回非零；成功收口时复位供 pwsh/CI 读取。
    $global:LASTEXITCODE = 0
}
finally {
    if ($testRoot.StartsWith($expectedPrefix, [System.StringComparison]::OrdinalIgnoreCase) -and
        (Test-Path -LiteralPath $testRoot)) {
        Remove-Item -LiteralPath $testRoot -Recurse -Force
    }
}
