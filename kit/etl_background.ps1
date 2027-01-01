# Keeps the ET RECORDING window out of the way: off screen, behind everything, never activated.
# Only touches etl.exe started with fmtest.cfg (the render), never a normal ET session.
# Runs until the file stop_bg exists next to this script. Started by Claude for fragmovie renders (Testi 12-30).
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W { [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags); }
"@
$stop = Join-Path $PSScriptRoot 'stop_bg'
while (-not (Test-Path $stop)) {
  Get-CimInstance Win32_Process -Filter "Name='etl.exe'" | Where-Object { $_.CommandLine -like '*fmtest.cfg*' } | ForEach-Object {
    $p = Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue
    if ($p -and $p.MainWindowHandle -ne 0) { [void][W]::SetWindowPos($p.MainWindowHandle, [IntPtr]1, 0, 5000, 0, 0, 0x0011) }   # HWND_BOTTOM, y 5000, NOSIZE + NOACTIVATE
  }
  Start-Sleep -Milliseconds 500
}
