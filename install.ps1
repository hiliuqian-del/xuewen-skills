<#
.SYNOPSIS
    Install or update Xuewen Skills to Claude Code, DeepSeek Harness (DSH), and/or Antigravity.

.EXAMPLE
    .\install.ps1 -Target all
    .\install.ps1 -Target antigravity -Skills zhouyi,bazi
#>
[CmdletBinding()]
param(
    [ValidateSet("claude", "dsh", "antigravity", "all")]
    [string]$Target = "all",
    [string[]]$Skills,
    [string]$CustomDir,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$AllSkills = @(
    "bazi", "guiguzi", "houhei", "kanyu", "liuyao",
    "meihua", "qimen", "sunzi-bingfa", "xinlixue", "zhouyi", "ziwei-doushu"
)

if (-not $Skills -or $Skills.Count -eq 0) {
    $Selected = $AllSkills
} else {
    $Selected = @()
    foreach ($item in $Skills) {
        foreach ($part in ($item -split ",")) {
            $t = $part.Trim()
            if ($t) {
                if ($AllSkills -notcontains $t) { throw "Unknown skill: $t" }
                $Selected += $t
            }
        }
    }
}

$Targets = @()
if ($CustomDir) {
    $Targets += $CustomDir
} else {
    if ($Target -in @("claude", "all"))      { $Targets += (Join-Path $env:USERPROFILE ".claude\skills") }
    if ($Target -in @("dsh", "all"))         { $Targets += (Join-Path $env:USERPROFILE ".dsh\skills") }
    if ($Target -in @("antigravity", "all")) { $Targets += (Join-Path $env:USERPROFILE ".gemini\config\skills") }
}

foreach ($destRoot in $Targets) {
    Write-Host "Target: $destRoot" -ForegroundColor Cyan
    if (-not $DryRun -and -not (Test-Path -LiteralPath $destRoot)) {
        New-Item -ItemType Directory -Path $destRoot -Force | Out-Null
    }
    foreach ($sk in $Selected) {
        $src = Join-Path $RepoRoot $sk
        $dst = Join-Path $destRoot $sk
        if ($DryRun) {
            Write-Host "  [DryRun] $src -> $dst"
            continue
        }
        if (Test-Path -LiteralPath $dst) {
            Remove-Item -LiteralPath $dst -Recurse -Force
        }
        Copy-Item -LiteralPath $src -Destination $dst -Recurse -Force
        Get-ChildItem -LiteralPath $dst -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
            Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
        Write-Host "  [OK] $sk" -ForegroundColor Green
    }
}
