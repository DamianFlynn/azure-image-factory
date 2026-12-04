$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$directory = 'C:\ProgramData\ImageFactory'
# Do not stop our own WinRM transport during the final remote command. Install
# credential-free first-boot cleanup, preserving any existing SetupComplete.
$cleanup = @'
$ErrorActionPreference = 'Stop'
Set-Item WSMan:\localhost\Service\Auth\Basic -Value $false
Get-ChildItem WSMan:\localhost\Listener | Where-Object { $_.Keys -contains 'Transport=HTTPS' } | Remove-Item -Recurse -Force
Get-NetFirewallRule -Name ImageFactoryBuildWinRM -ErrorAction SilentlyContinue | Remove-NetFirewallRule
Get-ChildItem Cert:\LocalMachine\My | Where-Object FriendlyName -eq ImageFactoryBuild | Remove-Item -Force
$account = Get-LocalUser -Name packer -ErrorAction SilentlyContinue
if ($account) {
    $sid = $account.SID.Value
    Remove-LocalUser -Name packer
    Get-CimInstance Win32_UserProfile | Where-Object SID -eq $sid | Remove-CimInstance
}
Set-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System' -Name LocalAccountTokenFilterPolicy -Value 0
Set-Service WinRM -StartupType Manual
Stop-Service WinRM -Force
Remove-Item 'C:\Windows\Temp\factory-sysprep.ps1' -Force -ErrorAction SilentlyContinue
'Complete' | Set-Content 'C:\ProgramData\ImageFactory\first-boot-cleanup.txt'
'@
$cleanup | Set-Content "$directory\FirstBootCleanup.ps1" -Encoding UTF8
$setupDirectory = "$env:WINDIR\Setup\Scripts"
New-Item -ItemType Directory -Path $setupDirectory -Force | Out-Null
$setup = "$setupDirectory\SetupComplete.cmd"
$existing = if (Test-Path $setup) { Get-Content $setup -Raw } else { '' }
$invoke = '@powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\ProgramData\ImageFactory\FirstBootCleanup.ps1'
($invoke + "`r`n" + $existing) | Set-Content $setup -Encoding ASCII
foreach ($name in @('WindowsAzureGuestAgent', 'RdAgent')) {
    if ((Get-Service $name).Status -ne 'Running') { throw "Azure agent service not ready: $name" }
}
Get-HotFix | Select-Object HotFixID,Description,InstalledOn | ConvertTo-Json | Set-Content "$directory\hotfixes-after.json" -Encoding UTF8
$unattend = "$env:WINDIR\System32\Sysprep\unattend.xml"
if (Test-Path $unattend) { Remove-Item $unattend -Force }
$process = Start-Process "$env:WINDIR\System32\Sysprep\Sysprep.exe" -ArgumentList '/oobe /generalize /quiet /quit' -PassThru -Wait
if ($process.ExitCode -ne 0) { throw "Sysprep failed: $($process.ExitCode); inspect Sysprep/Panther locally" }
$deadline = (Get-Date).AddMinutes(15)
do {
    $state = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Setup\State').ImageState
    if ($state -eq 'IMAGE_STATE_GENERALIZE_RESEAL_TO_OOBE') { break }
    if ((Get-Date) -gt $deadline) { throw "Sysprep did not reach generalized state: $state" }
    Start-Sleep -Seconds 10
} while ($true)
Write-Output 'FACTORY_WINDOWS_SYSPREP_GENERALIZED'
