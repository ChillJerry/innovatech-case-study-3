param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("Finance", "ITSupport")]
    [string]$Role
)

$ErrorActionPreference = "Stop"

$applications = @{
    Finance = @{
        Installer = "LibreOffice_26.8.3_Win_x86-64.msi"
        Executable = "C:\Program Files\LibreOffice\program\soffice.exe"
    }
    ITSupport = @{
        Installer = "7z2606-x64.msi"
        Executable = "C:\Program Files\7-Zip\7z.exe"
    }
}

$app = $applications[$Role]
$installer = Join-Path $PSScriptRoot $app.Installer
$logDirectory = "C:\ProgramData\Innovatech\Logs"

if (Test-Path $app.Executable) {
    Write-Output "ALREADY INSTALLED: $Role application"
    exit 0
}

if (-not (Test-Path $installer)) {
    throw "Installer not found: $installer"
}

New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null

$logFile = Join-Path $logDirectory "$Role-install.log"
$arguments = "/i `"$installer`" /qn /norestart /L*v `"$logFile`""

$process = Start-Process -FilePath "msiexec.exe" -ArgumentList $arguments -Wait -PassThru

if ($process.ExitCode -notin @(0, 3010)) {
    throw "Installation failed with exit code $($process.ExitCode)"
}

if (-not (Test-Path $app.Executable)) {
    throw "Application executable not found after installation"
}

Write-Output "SUCCESS: $Role application installed. Exit code: $($process.ExitCode)"
