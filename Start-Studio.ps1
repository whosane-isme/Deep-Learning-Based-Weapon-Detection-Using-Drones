$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$nodePath = (Get-Command node.exe).Source.Replace('\','/')
$entry = (Resolve-Path ./server.js).Path.Replace('\','/')
& codex.cmd -c "mcp_servers.dronesafe.command='$nodePath'" -c "mcp_servers.dronesafe.args=['$entry']" @args
