# Parse, never execute, Windows-only customization on the Linux CI runner.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
foreach ($file in Get-ChildItem "$PSScriptRoot/../images/windows/*.ps1") {
    $tokens = $null
    $errors = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile($file.FullName, [ref]$tokens, [ref]$errors)
    if ($errors.Count -gt 0) { throw "$($file.Name): $($errors.Message -join '; ')" }
    Write-Output "PARSE PASS $($file.Name) (not guest execution)"
}
