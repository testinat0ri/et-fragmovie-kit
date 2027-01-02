@echo off
rem Builds the demo tools in bin\ from source. Needs Visual Studio Build Tools with C++.
rem usage: build_udt.bat <folder of a clone of https://github.com/Oksii/uberdemotools>
for /f "usebackq delims=" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -property installationPath`) do set VS=%%i
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
set OUT=%~dp0..\bin
cd /d "%~1\UDT_DLL" || exit /b 1
if not exist obj mkdir obj
set FL=/nologo /O2 /MT /GR- /W0 /std:c++14 /DUDT_CREATE_DLL /DNDEBUG /D_CRT_SECURE_NO_WARNINGS /Iinclude /Isrc /Isrc\apps
cl %FL% /c /MP /Foobj\ src\*.cpp || exit /b 2
lib /nologo /out:obj\udt_core.lib obj\*.obj || exit /b 3
for %%a in (converter json) do (
  cl %FL% /Fe"%OUT%\UDT_%%a.exe" /Foobj\ src\apps\app_demo_%%a.cpp src\apps\shared.cpp obj\udt_core.lib winmm.lib || exit /b 4
)
del "%OUT%\*.lib" "%OUT%\*.exp" 2>nul
echo BUILD_OK
