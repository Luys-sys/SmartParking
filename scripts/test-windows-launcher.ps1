#Requires -Version 7.4
$ErrorActionPreference = 'Stop'
$launcher = Join-Path $PSScriptRoot 'start-windows-demo.ps1'
$errors = $null
$tokens = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($launcher, [ref]$tokens, [ref]$errors)
if ($errors.Count) { throw ($errors | Out-String) }
$assignments = @($ast.FindAll({
    param($node)
    $node -is [System.Management.Automation.Language.AssignmentStatementAst] -and
    $node.Left.Extent.Text -eq '$pyArgs'
}, $true))
if ($assignments.Count -ne 2) { throw 'Expected Python argument assignments in Prepare and Viewer.' }
foreach ($assignment in $assignments) {
    $source = $assignment.Extent.Text.Replace('$IsWindows', '$simulateWindows')
    $template = @'
param([bool]$simulateWindows)
__ASSIGNMENT__
if ($pyArgs -isnot [array]) { throw 'Native argument prefix is not an array.' }
,($pyArgs + @('scripts/fetch-edge-assets.py', '--clip', 'Garage'))
'@
    $run = [scriptblock]::Create($template.Replace('__ASSIGNMENT__', $source))
    $windows = & $run $true
    $linux = & $run $false
    if (($windows -join '|') -cne '-3.12|scripts/fetch-edge-assets.py|--clip|Garage' -or
        ($linux -join '|') -cne 'scripts/fetch-edge-assets.py|--clip|Garage') {
        throw 'Incorrect argument vector.'
    }
}
Write-Output 'PASS Windows and Linux launcher argument vectors'
