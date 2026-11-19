param([Parameter(Mandatory=$true)][string]$InputPath,[Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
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
    try {
        if ($null -ne $documentInstance) {
            try { $documentInstance.Close([ref]0) }
            finally { [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($documentInstance) }
        }
    } finally {
        if ($null -ne $wordInstance) {
            try { $wordInstance.Quit([ref]0) }
            finally { [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($wordInstance) }
        }
    }
}
