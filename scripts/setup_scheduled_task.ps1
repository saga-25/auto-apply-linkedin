$taskName = "LinkedInAutoApplier"
$scriptPath = "c:\Users\Priyanka\Desktop\VSCode\Copilot\Auto_job_applier_linkedIn\scripts\automated_run.ps1"
$action = "powershell.exe -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$scriptPath`""

# Create the task initially
schtasks /create /tn $taskName /tr $action /sc hourly /mo 3 /f

if ($LASTEXITCODE -eq 0) {
    # Fine-tune settings using PowerShell cmdlets
    try {
        $task = Get-ScheduledTask -TaskName $taskName
        $task.Settings.StopIfGoingOnBatteries = $false
        $task.Settings.DisallowStartIfOnBatteries = $false
        $task.Settings.StartWhenAvailable = $true
        Set-ScheduledTask -InputObject $task
        Write-Host "Successfully configured scheduled task: $taskName"
    } catch {
        Write-Warning "Task created but failed to fine-tune battery settings: $($_.Exception.Message)"
    }
} else {
    Write-Error "Failed to create scheduled task."
}
