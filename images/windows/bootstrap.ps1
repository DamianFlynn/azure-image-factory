# IMDS user data is source code, never a password or other credential.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Enable-PSRemoting -Force -SkipNetworkProfileCheck
New-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System' -Name LocalAccountTokenFilterPolicy -Value 1 -PropertyType DWord -Force | Out-Null
Set-Item WSMan:\localhost\Service\Auth\Basic -Value $true
Set-Item WSMan:\localhost\Service\AllowUnencrypted -Value $false
Get-ChildItem WSMan:\localhost\Listener | Where-Object { $_.Keys -contains 'Transport=HTTP' } | Remove-Item -Recurse -Force
Get-NetFirewallRule -Name 'WINRM-HTTP-In-TCP*' -ErrorAction SilentlyContinue | Disable-NetFirewallRule
Get-NetFirewallRule -Name 'RemoteDesktop*' -ErrorAction SilentlyContinue | Disable-NetFirewallRule
$certificate = New-SelfSignedCertificate -DnsName $env:COMPUTERNAME -CertStoreLocation Cert:\LocalMachine\My -FriendlyName ImageFactoryBuild -NotAfter (Get-Date).AddHours(4)
New-Item WSMan:\localhost\Listener -Transport HTTPS -Address '*' -CertificateThumbPrint $certificate.Thumbprint -Force | Out-Null
New-NetFirewallRule -Name ImageFactoryBuildWinRM -DisplayName 'Temporary factory runner HTTPS' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 5986 -RemoteAddress '${runner_cidr}' -Profile Any | Out-Null
Set-Service WinRM -StartupType Automatic
Restart-Service WinRM
Write-Output 'FACTORY_WINDOWS_HTTPS_READY'
