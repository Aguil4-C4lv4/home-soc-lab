# Fase 2 (opcional): víctima Windows 11 con Sysmon + agente Wazuh
# Ejecutar en PowerShell como Administrador DENTRO de la VM Windows del lab.
# Uso: .\install-sysmon.ps1 -Manager 10.10.10.5 -WazuhVersion 4.14.1
param(
  [Parameter(Mandatory=$true)][string]$Manager,
  [string]$WazuhVersion = "4.14.1"
)
$ErrorActionPreference = "Stop"
$tmp = "$env:TEMP\soclab"; New-Item -ItemType Directory -Force -Path $tmp | Out-Null

Write-Host "[1/4] Descargando Sysmon y config de SwiftOnSecurity"
Invoke-WebRequest https://download.sysinternals.com/files/Sysmon.zip -OutFile "$tmp\Sysmon.zip"
Expand-Archive "$tmp\Sysmon.zip" -DestinationPath "$tmp\Sysmon" -Force
Invoke-WebRequest https://raw.githubusercontent.com/SwiftOnSecurity/sysmon-config/master/sysmonconfig-export.xml -OutFile "$tmp\sysmonconfig.xml"

Write-Host "[2/4] Instalando Sysmon"
& "$tmp\Sysmon\Sysmon64.exe" -accepteula -i "$tmp\sysmonconfig.xml"

Write-Host "[3/4] Instalando agente Wazuh $WazuhVersion"
$msi = "$tmp\wazuh-agent.msi"
Invoke-WebRequest "https://packages.wazuh.com/4.x/windows/wazuh-agent-$WazuhVersion-1.msi" -OutFile $msi
Start-Process msiexec.exe -Wait -ArgumentList "/i `"$msi`" /q WAZUH_MANAGER=`"$Manager`" WAZUH_AGENT_NAME=`"win11-victim`""

Write-Host "[4/4] Agregando canal Sysmon y PowerShell al agente"
$conf = "C:\Program Files (x86)\ossec-agent\ossec.conf"
@"

<ossec_config>
  <localfile>
    <location>Microsoft-Windows-Sysmon/Operational</location>
    <log_format>eventchannel</log_format>
  </localfile>
  <localfile>
    <location>Microsoft-Windows-PowerShell/Operational</location>
    <log_format>eventchannel</log_format>
  </localfile>
</ossec_config>
"@ | Add-Content -Path $conf
# Logging de bloques de script de PowerShell (Event ID 4104)
New-Item -Path "HKLM:\SOFTWARE\Policies\Microsoft\Windows\PowerShell\ScriptBlockLogging" -Force | Out-Null
Set-ItemProperty -Path "HKLM:\SOFTWARE\Policies\Microsoft\Windows\PowerShell\ScriptBlockLogging" -Name EnableScriptBlockLogging -Value 1
# Auditoría de logons fallidos
auditpol /set /subcategory:"Logon" /success:enable /failure:enable | Out-Null
Restart-Service -Name WazuhSvc
Write-Host "Listo. Verificá el agente en el dashboard: Agents > win11-victim"
