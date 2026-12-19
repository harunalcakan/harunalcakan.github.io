@echo off
start "Portfolio editor" wsl.exe -- bash -lc "cd ~/harunalcakan-portfolio && (curl -fsS http://127.0.0.1:8765/api/state > /dev/null 2>&1 || exec .venv/bin/python tools/editor.py)"
powershell.exe -NoProfile -Command "$url='http://localhost:8765/'; for($i=0;$i -lt 30;$i++){try{$null=Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 1; Start-Process $url; exit 0}catch{Start-Sleep -Seconds 1}}; Write-Host 'Editor could not be reached. Check the WSL window.'; Read-Host 'Press Enter'"
