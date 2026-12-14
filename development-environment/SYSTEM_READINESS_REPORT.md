# System Readiness Report

> **Check Date**: 2026-12-12 | **Branch**: `dev` | **OS**: Windows 11 (PowerShell `5.1.26100.9818`)

## 1. Software & Hardware Inventory

| Component | Status | Observed / Reported | Sandbox vs Host Note |
|---|---|---|---|
| **Python** | ✅ Installed | `3.13.1` & `3.9.13` (`uv python list`) | `3.12` not installed globally; `uv` can install `3.12` locally without modifying PATH |
| **uv** | ✅ Installed | `0.9.18` | Ready for locked backend sync |
| **Node.js / npm** | ✅ Installed | `v25.2.1` / `11.21.1` | Newer than CI's Node 20; compatible with Next.js 15 |
| **Git** | ✅ Installed | `2.53.0.windows.2` | Ready |
| **Docker / Compose** | ❌ Not Found | `docker` not on PATH | Host absence (not merely sandbox) |
| **WSL** | ⚠️ Binary Present | `C:\WINDOWS\system32\wsl.exe` | `wsl --status` returned `Wsl/E_ACCESSDENIED` in sandbox; verify on host |
| **PostgreSQL / Redis** | ❌ Not Found | `psql`, `redis-server` not on PATH | Host absence |
| **RAM / VRAM** | ⚠️ Reported | 8 GB RAM / GTX 1650 (4 GB VRAM) | `Get-CimInstance` blocked in sandbox |
| **Ports** | ✅ Free | `3000, 3001, 5432, 6379, 8000, 9000` | None occupied |

## 2. Manual Host Verification Commands (PowerShell)

Run these on your host terminal if you want to confirm RAM, disk, and WSL status outside the sandbox:
```powershell
Get-CimInstance Win32_ComputerSystem | Select-Object @{N='RAM_GB';E={[math]::Round($_.TotalPhysicalMemory/1GB,2)}}
Get-PSDrive C | Select-Object @{N='Free_GB';E={[math]::Round($_.Free/1GB,2)}}
wsl --status
```
