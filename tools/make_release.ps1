param([string]$Rom, [string]$BuildDir='build_release', [string]$EngineRoot, [string]$RecompUi, [switch]$SkipBuild)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
if (-not $EngineRoot) { $EngineRoot=Join-Path $root 'nesrecomp' }
if (-not $Rom) {
    $images=@(Get-ChildItem -LiteralPath $root -File | Where-Object { $_.Extension -ieq '.nes' })
    if ($images.Count -eq 1) { $Rom=$images[0].FullName }
}
& (Join-Path $EngineRoot 'tools/package_cycle_windows.ps1') -ProjectRoot $root -Target 'SuperMarioBros3Recomp' -Title 'Super Mario Bros. 3' -BuildDir $BuildDir -Rom $Rom -EngineRoot $EngineRoot -RecompUi $RecompUi -SkipBuild:$SkipBuild -GameNotes 'Adaptive Widescreen (Experimental) starts enabled with Fit for fresh profiles. Existing saved player choices are preserved. Fit and fixed 16:9, 21:9 and 32:9 views are available in Mods. Native object capacity and unusual-room/actor limits remain; see WIDESCREEN.md in the source repository.'
