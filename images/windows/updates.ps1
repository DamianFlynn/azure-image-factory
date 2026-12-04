# Native Windows Update API: no downloaded executable script or extra plugin.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$round = $env:FACTORY_UPDATE_ROUND
if ($round -notin @('1', '2')) { throw 'Expected bounded update round 1 or 2' }
$session = New-Object -ComObject Microsoft.Update.Session
$session.ClientApplicationID = 'ImageFactory'
$searcher = $session.CreateUpdateSearcher()
$result = $searcher.Search("IsInstalled=0 and IsHidden=0 and Type='Software' and AutoSelectOnWebSites=1")
$updates = New-Object -ComObject Microsoft.Update.UpdateColl
$inventory = @()
foreach ($update in $result.Updates) {
    if (-not $update.EulaAccepted) { $update.AcceptEula() }
    [void]$updates.Add($update)
    $inventory += [ordered]@{ title = $update.Title; identity = $update.Identity.UpdateID; revision = $update.Identity.RevisionNumber; kb = @($update.KBArticleIDs) }
}
$record = [ordered]@{ round = $round; count = $updates.Count; updates = $inventory; rebootRequired = $false }
if ($updates.Count -gt 0) {
    $downloader = $session.CreateUpdateDownloader()
    $downloader.Updates = $updates
    $download = $downloader.Download()
    if ([int]$download.ResultCode -ne 2) { throw "Windows Update download failed: $($download.ResultCode)" }
    $installer = $session.CreateUpdateInstaller()
    $installer.Updates = $updates
    $installed = $installer.Install()
    $record.installResult = [int]$installed.ResultCode
    $record.rebootRequired = $installed.RebootRequired
    $record | ConvertTo-Json -Depth 6 | Set-Content "C:\ProgramData\ImageFactory\updates-$round.json" -Encoding UTF8
    if ([int]$installed.ResultCode -ne 2) { throw "Windows Update installation failed: $($installed.ResultCode)" }
} else {
    $record | ConvertTo-Json -Depth 6 | Set-Content "C:\ProgramData\ImageFactory\updates-$round.json" -Encoding UTF8
}
Write-Output "FACTORY_WINDOWS_UPDATE_ROUND_${round}_COMPLETE count=$($updates.Count)"
