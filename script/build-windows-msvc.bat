@echo off
setlocal
set "suffix="
if "%~1"=="2026" (
    set "suffix= 2026"
) else if not "%~1"=="" if not "%~1"=="2022" (
    echo Usage: %~nx0 [2022^|2026] 1>&2
    exit /b 2
)

pushd "%~dp0.." || exit /b 1
echo [1/2] Configuring CMake...
cmake --preset="Windows Config MSVC%suffix%"
if errorlevel 1 goto done

echo [2/2] Building Release version...
cmake --build --preset="Windows Release Build MSVC%suffix%"
:done
set "result=%errorlevel%"
popd
exit /b %result%
