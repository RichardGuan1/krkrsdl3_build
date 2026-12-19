#requires -Version 5.1
# Run from PowerShell before CMake. Only this process receives VCPKG_ROOT.
$ErrorActionPreference = 'Stop'
# An empty repository has no HEAD yet. Check native exit codes explicitly.
$PSNativeCommandUseErrorActionPreference = $false
$root = Split-Path -Parent $PSScriptRoot
$manifest = Get-Content -LiteralPath "$root/vcpkg.json" -Raw | ConvertFrom-Json
$revision = $manifest.'builtin-baseline'
if ($revision -notmatch '^[0-9a-f]{40}$') {
    throw 'Expected a git commit in vcpkg.json builtin-baseline.'
}

# Keep each baseline separate. Never switch or update an existing checkout.
$registry = Join-Path $root "out/vcpkg-$($revision.Substring(0, 12))"
if (-not (Test-Path -LiteralPath $registry)) {
    git init --quiet $registry
    if ($LASTEXITCODE) { throw 'Cannot initialize vcpkg checkout.' }
}
if (-not (Test-Path -LiteralPath "$registry/.git" -PathType Container)) {
    throw "Not a dedicated git checkout: $registry"
}
$head = git -C $registry rev-parse --verify --quiet HEAD
if ($LASTEXITCODE -eq 1) {
    git -C $registry fetch --depth 1 https://github.com/microsoft/vcpkg.git $revision
    if ($LASTEXITCODE) { throw 'Cannot fetch the pinned vcpkg commit.' }
    git -C $registry checkout --detach --quiet $revision
    if ($LASTEXITCODE) { throw 'Cannot check out the pinned vcpkg commit.' }
    $head = git -C $registry rev-parse HEAD
}
if ($LASTEXITCODE -or $head -ne $revision) {
    throw "Expected $revision, found $head in $registry. Choose a clean checkout."
}

$metadata = ConvertFrom-StringData (Get-Content -LiteralPath "$registry/scripts/vcpkg-tool-metadata.txt" -Raw)
$tag = $metadata.VCPKG_TOOL_RELEASE_TAG
if (-not $tag) { throw 'Missing vcpkg tool release tag.' }
$tool = Join-Path $registry 'vcpkg.exe'
if (-not (Test-Path -LiteralPath $tool -PathType Leaf)) {
    & "$registry/bootstrap-vcpkg.bat" -disableMetrics
    if ($LASTEXITCODE) { throw 'Cannot bootstrap vcpkg.' }
}
$version = & $tool version --disable-metrics
if ($LASTEXITCODE -or -not ($version -match [regex]::Escape($tag))) {
    throw "Expected vcpkg tool $tag. Run $registry/bootstrap-vcpkg.bat -disableMetrics to restore it."
}
$env:VCPKG_ROOT = $registry
Write-Host "VCPKG_ROOT=$registry (registry $revision, tool $tag)"
