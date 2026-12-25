param([Parameter(Mandatory=$true)][string]$OutputDirectory)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class RiakNativeIcons {
    [DllImport("shell32.dll", CharSet=CharSet.Unicode)]
    public static extern uint ExtractIconEx(string path, int index, out IntPtr large, out IntPtr small, uint count);
    [DllImport("user32.dll")] public static extern bool DestroyIcon(IntPtr icon);
}
'@
New-Item -ItemType Directory -Path $OutputDirectory -Force | Out-Null
$sources = @{
    folder = "$env:SystemRoot\explorer.exe"
    note = "$env:SystemRoot\System32\notepad.exe"
    calc = "$env:SystemRoot\System32\calc.exe"
    terminal = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
    bash = "$env:ProgramFiles\Git\usr\bin\mintty.exe"
    task_manager = "$env:SystemRoot\System32\Taskmgr.exe"
    settings = "$env:SystemRoot\ImmersiveControlPanel\SystemSettings.exe"
    browser = "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
}
foreach ($entry in $sources.GetEnumerator()) {
    if (!(Test-Path -LiteralPath $entry.Value)) { continue }
    $large = [IntPtr]::Zero
    $small = [IntPtr]::Zero
    try {
        [void][RiakNativeIcons]::ExtractIconEx($entry.Value, 0, [ref]$large, [ref]$small, 1)
        if ($large -ne [IntPtr]::Zero) {
            $icon = [System.Drawing.Icon]::FromHandle($large)
            $bitmap = $icon.ToBitmap()
            try {
                $bitmap.Save((Join-Path $OutputDirectory ($entry.Key + '.png')), [System.Drawing.Imaging.ImageFormat]::Png)
            } finally { $bitmap.Dispose(); $icon.Dispose() }
        }
    } finally {
        if ($large -ne [IntPtr]::Zero) { [void][RiakNativeIcons]::DestroyIcon($large) }
        if ($small -ne [IntPtr]::Zero) { [void][RiakNativeIcons]::DestroyIcon($small) }
    }
}
