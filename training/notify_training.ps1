param([string]$Title, [string]$Message)
$ErrorActionPreference = 'Stop'
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.UI.Notifications.ToastNotification, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
$trainingToastXml = New-Object Windows.Data.Xml.Dom.XmlDocument
$trainingToastXml.LoadXml('<toast><visual><binding template="ToastGeneric"><text></text><text></text></binding></visual></toast>')
$trainingToastText = $trainingToastXml.GetElementsByTagName('text')
$trainingToastText.Item(0).AppendChild($trainingToastXml.CreateTextNode($Title)) | Out-Null
$trainingToastText.Item(1).AppendChild($trainingToastXml.CreateTextNode($Message)) | Out-Null
$trainingToast = [Windows.UI.Notifications.ToastNotification]::new($trainingToastXml)
$trainingToast.Tag = 'ocr-full-training'
$trainingToast.Group = 'OCR'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Microsoft.Windows.PowerShell').Show($trainingToast)
Write-Output 'Notification accepted by Windows.'
