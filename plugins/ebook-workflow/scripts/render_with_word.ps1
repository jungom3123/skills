param([Parameter(Mandatory=$true)][string]$InputPath,[Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
$wordInstance = $null
$documentInstance = $null
try {
    $wordInstance = New-Object -ComObject Word.Application
    $wordInstance.Visible = $false
    $wordInstance.DisplayAlerts = 0
    $documentInstance = $wordInstance.Documents.Open($InputPath, $false, $true)
    [void]$documentInstance.Fields.Update()
    foreach ($contentsTable in $documentInstance.TablesOfContents) { [void]$contentsTable.Update() }
    $documentInstance.ExportAsFixedFormat($OutputPath, 17)
    Write-Output ("Microsoft Word " + $wordInstance.Version)
} finally {
    if ($null -ne $documentInstance) { $documentInstance.Close(0); [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($documentInstance) }
    if ($null -ne $wordInstance) { $wordInstance.Quit(0); [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($wordInstance) }
}
