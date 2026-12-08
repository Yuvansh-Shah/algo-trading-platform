@echo off
rem Point-in-time archive capture (engine/archive.py). Runs from Windows Task Scheduler on the
rem spare PC; writes to a private OneDrive folder, never to the repo. Register with
rem scripts\register_archive_tasks.cmd (run it once yourself; it is not run automatically).
setlocal
if "%ARCHIVE_DIR%"=="" set "ARCHIVE_DIR=%OneDriveConsumer%\algo-archive"
if "%ARCHIVE_DIR%"=="\algo-archive" set "ARCHIVE_DIR=%USERPROFILE%\algo-archive"
if not exist "%ARCHIVE_DIR%" mkdir "%ARCHIVE_DIR%"
cd /d "%~dp0.."
python -m engine.archive capture >> "%ARCHIVE_DIR%\capture.log" 2>&1
endlocal
