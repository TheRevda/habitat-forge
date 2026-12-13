$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
$vswhere="${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$installation=& $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if(!$installation){throw 'Install Visual Studio C++ desktop build tools first.'}
$toolchain=(Get-ChildItem "$installation\VC\Tools\MSVC" -Directory | Sort-Object Name -Descending | Select-Object -First 1).FullName
$compiler="$toolchain\bin\Hostx64\x64\cl.exe"
$sdk="${env:ProgramFiles(x86)}\Windows Kits\10"
$version=(Get-ChildItem "$sdk\Lib" -Directory | Where-Object {Test-Path "$($_.FullName)\um\x64\kernel32.lib"} | Sort-Object Name -Descending | Select-Object -First 1).Name
if(!$version){throw 'Install a Windows SDK first.'}
$env:INCLUDE="$toolchain\include;$sdk\Include\$version\ucrt;$sdk\Include\$version\shared;$sdk\Include\$version\um"
$env:LIB="$toolchain\lib\x64;$sdk\Lib\$version\ucrt\x64;$sdk\Lib\$version\um\x64"
New-Item Build -ItemType Directory -Force | Out-Null
& $compiler /nologo /std:c++17 /EHsc /O2 /MT native/main.cpp /FoBuild/main.obj /FeBuild/habitat_erosion.exe
if($LASTEXITCODE -ne 0){throw 'Native build failed'}
& $compiler /nologo /std:c++17 /EHsc /O2 /MT native/tests.cpp /FoBuild/tests.obj /FeBuild/erosion_tests.exe
if($LASTEXITCODE -ne 0){throw 'Native test build failed'}
& ./Build/erosion_tests.exe
if($LASTEXITCODE -ne 0){throw 'Native tests failed'}
} finally {Pop-Location}
