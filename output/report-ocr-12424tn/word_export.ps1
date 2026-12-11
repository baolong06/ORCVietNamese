param([string]$InputFile, [string]$OutputPdf, [switch]$Update)
$ErrorActionPreference = 'Stop'
$word = $null
$doc = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.Options.SaveNormalPrompt = $false
    $doc = $word.Documents.Open($InputFile, $false, (-not $Update.IsPresent))
    if ($Update) {
        $doc.Fields.Update() | Out-Null
        foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
        foreach ($tof in $doc.TablesOfFigures) { $tof.Update() }
        $doc.Repaginate()
        $doc.Fields.Update() | Out-Null
        foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
        $doc.Save()
    }
    $doc.Repaginate()
    $pages = $doc.ComputeStatistics(2)
    $doc.ExportAsFixedFormat($OutputPdf, 17)
    Write-Output "pages=$pages pdf=$OutputPdf"
    $doc.Close(0)
    $doc = $null
} finally {
    if ($doc) { $doc.Close(0) }
    if ($word) { try { $word.Quit() } catch { } }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
