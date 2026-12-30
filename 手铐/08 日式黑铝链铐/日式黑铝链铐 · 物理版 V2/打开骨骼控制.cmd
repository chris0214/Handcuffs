@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
set "APP="
if defined BLENDER_EXE if exist "%BLENDER_EXE%" set "APP=%BLENDER_EXE%"
for %%V in (5.3) do if not defined APP if exist "%ProgramFiles%\Blender Foundation\Blender %%V\blender.exe" set "APP=%ProgramFiles%\Blender Foundation\Blender %%V\blender.exe"
for %%V in (5.3.1) do if not defined APP if exist "M:\blender-%%V-windows-x64\blender-%%V-windows-x64\blender.exe" set "APP=M:\blender-%%V-windows-x64\blender-%%V-windows-x64\blender.exe"
if not defined APP for %%B in (blender.exe) do if not "%%~$PATH:B"=="" set "APP=%%~$PATH:B"
set "MODEL=%~dp001 日式黑铝链铐 · 动画控制.blend"
set "PANEL=%~dp0JP240_panel.py"
if not defined APP goto missing
if not exist "%MODEL%" goto missing
if not exist "%PANEL%" goto missing
if /i "%~1"=="--check" goto test
start "" "%APP%" --disable-autoexec "%MODEL%" --python "%PANEL%"
exit /b %errorlevel%
:test
"%APP%" -b -t 4 --factory-startup --disable-autoexec --python-exit-code 1 "%MODEL%" --python "%PANEL%" --python-expr "import bpy; assert bpy.context.mode=='POSE'; assert bpy.types.JP240_PT_controls.poll(bpy.context); assert bpy.types.JP240_PT_physics.poll(bpy.context); print('PANEL_OK',bpy.context.scene.name)"
exit /b %errorlevel%
:missing
echo 请先完整解压，确认本机已安装 Blender。也可直接打开工程，在文本编辑器中运行内置控制面板。
if /i not "%~1"=="--check" pause
exit /b 1
