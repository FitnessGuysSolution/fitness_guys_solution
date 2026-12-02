[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string] $InputPath,
    [Parameter(Mandatory = $true)][string] $OutputPath
)

$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $InputPath).Path
$alreadyRunning = [bool](Get-Process -Name 'POWERPNT' -ErrorAction SilentlyContinue)
$app = $null
$document = $null

try {
    $app = New-Object -ComObject PowerPoint.Application
    # Open read-only, leave the presentation window hidden, and export as ppSaveAsPDF.
    $document = $app.Presentations.Open($source, -1, 0, 0)
    $document.SaveAs($OutputPath, 32)
}
finally {
    if ($null -ne $document) {
        $document.Close()
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($document)
    }
    if ($null -ne $app) {
        if (-not $alreadyRunning) {
            $app.Quit()
        }
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($app)
    }
}
