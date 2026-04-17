$workingDir = "c:\Users\Priyanka\Desktop\VSCode\Copilot\Auto_job_applier_linkedIn"
Set-Location $workingDir
$env:RUN_IN_BACKGROUND = "True"
$pythonExe = Join-Path $workingDir ".venv\Scripts\python.exe"

Write-Host "Starting LinkedIn auto-applier..."
& $pythonExe "runAiBot.py"
$botExitCode = $LASTEXITCODE

Write-Host "Refreshing markdown application log..."
& $pythonExe "scripts\sync_markdown_log.py"
$syncExitCode = $LASTEXITCODE

Write-Host "Refreshing markdown skipped jobs log..."
& $pythonExe "scripts\sync_skipped_log.py"

Write-Host "Bot exit code: $botExitCode"
Write-Host "Sync exit code: $syncExitCode"

exit $botExitCode
