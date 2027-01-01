# Stops only the ET render instance (started with fmtest.cfg). Never a normal ET session.
Get-CimInstance Win32_Process -Filter "Name='etl.exe'" | Where-Object { $_.CommandLine -like '*fmtest.cfg*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
