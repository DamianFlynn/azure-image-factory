$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($env:FACTORY_DELIBERATE_FAILURE -eq 'true') {
    Write-Output 'FACTORY_EXPECTED_FAILURE_42'
    exit 42
}
$directory = 'C:\ProgramData\ImageFactory'
New-Item -ItemType Directory -Path $directory -Force | Out-Null
$os = Get-CimInstance Win32_OperatingSystem
if ($os.BuildNumber -ne '26100' -or $os.ProductType -eq 1) { throw 'Expected Windows Server 2025, not a desktop OS' }
Set-NetFirewallProfile -Profile Domain,Private,Public -Enabled True -DefaultInboundAction Block
foreach ($name in @('WindowsAzureGuestAgent', 'RdAgent')) {
    $service = Get-Service -Name $name
    if ($service.Status -ne 'Running') { throw "Required Azure service is not running: $name" }
}
$metadata = [ordered]@{
    version = $env:FACTORY_VERSION
    commit = $env:FACTORY_COMMIT
    caption = $os.Caption
    build = $os.BuildNumber
    updatesAreRolling = $true
    noAvdOrDomainRegistration = $true
}
$metadata | ConvertTo-Json | Set-Content "$directory\source.json" -Encoding UTF8
Get-HotFix | Select-Object HotFixID,Description,InstalledOn | ConvertTo-Json | Set-Content "$directory\hotfixes-before.json" -Encoding UTF8
Write-Output 'FACTORY_WINDOWS_BASELINE_READY'
