# 07 · Fase 2 (opcional): víctima Windows

Windows no puede correr dentro de Kali (no hay virtualización anidada en este host), así que esta fase usa **una segunda VM** en VirtualBox. Ya tenés una VM Windows 11 creada; si preferís empezar de cero, Microsoft ofrece **Windows 11 Enterprise Evaluation** (90 días gratis) en el Evaluation Center.

## Red entre Kali y Windows

1. VirtualBox → Archivo → Herramientas → *Network Manager* → *NAT Networks* → crear `SOCLAB-NAT`, CIDR `10.10.10.0/24`, DHCP activado.
2. Kali: agregá un **segundo adaptador** (Adaptador 2) conectado a *Red NAT* `SOCLAB-NAT`. Kali queda con una IP tipo `10.10.10.5`.
3. Windows: Adaptador 1 en *Red NAT* `SOCLAB-NAT`.
4. RAM: Windows con 4 GB → Kali 12 + Windows 4 = 16 GB, te quedan ~12 GB para el host.

> La NAT Network sí sale a internet (para instalar Sysmon y el agente). Cuando termines la instalación, en *Network Manager* desmarcá la opción de salida o desconectá el adaptador de Windows mientras ejecutás pruebas, y tomá un snapshot antes.

## Instalar Sysmon + agente

Copiá [`configs/windows/install-sysmon.ps1`](../configs/windows/install-sysmon.ps1) a la VM Windows y, en PowerShell como administrador:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\install-sysmon.ps1 -Manager 10.10.10.5 -WazuhVersion 4.14.1   # IP de Kali y misma versión que el manager
```

El manager en Docker publica 1514/1515 en todas las interfaces de Kali, así que el agente Windows se registra solo.

## Atomic Red Team

```powershell
IEX (IWR 'https://raw.githubusercontent.com/redcanaryco/invoke-atomicredteam/master/install-atomicredteam.ps1' -UseBasicParsing)
Install-AtomicRedTeam -getAtomics
```

Desactivá temporalmente la protección en tiempo real de Defender **solo en esta VM** para que los tests de credenciales no se bloqueen, y ejecutá los tests de [03-escenarios-ataque.md](03-escenarios-ataque.md#fase-2-opcional--windows). Reglas que se activan: 100150–100161.
