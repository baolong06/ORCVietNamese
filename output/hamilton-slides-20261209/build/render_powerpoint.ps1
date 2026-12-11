param([string]$Deck, [string]$RenderDir, [string]$Pdf)
$ErrorActionPreference = 'Stop'
$app = $null
$deckObject = $null
try {
    New-Item -ItemType Directory -Force -Path $RenderDir | Out-Null
    $app = New-Object -ComObject PowerPoint.Application
    $app.DisplayAlerts = 1
    $deckObject = $app.Presentations.Open($Deck, -1, 0, 0)
    $issues = @()
    foreach ($slide in $deckObject.Slides) {
        $name = 'slide-{0:D2}.png' -f $slide.SlideIndex
        $slide.Export((Join-Path $RenderDir $name), 'PNG', 1600, 900)
        foreach ($shape in $slide.Shapes) {
            if ($shape.HasTextFrame -eq -1 -and $shape.TextFrame2.HasText -eq -1) {
                $tf = $shape.TextFrame2
                $text = $tf.TextRange.Text
                if ($tf.TextRange.BoundHeight -gt ($shape.Height + 3)) {
                    $issues += [pscustomobject]@{slide=$slide.SlideIndex; shape=$shape.Name; text=$text; height=$shape.Height; boundHeight=$tf.TextRange.BoundHeight}
                }
            }
        }
    }
    $deckObject.SaveAs($Pdf, 32)
    @{slides=$deckObject.Slides.Count;overflow=$issues} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $RenderDir 'native-qa.json') -Encoding utf8
    Write-Output "Rendered $($deckObject.Slides.Count) slides in PowerPoint."
} finally {
    if ($deckObject) { try { $deckObject.Close() } catch {} }
    if ($app) { try { $app.Quit() } catch {} }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
