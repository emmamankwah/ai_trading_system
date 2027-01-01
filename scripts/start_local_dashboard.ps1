<#
.SYNOPSIS
    Start the local AI Forex FastAPI backend (127.0.0.1:8000) and React dashboard (127.0.0.1:5173).
    Zero hardcoded credentials: reads API_OPERATOR_PASSWORD_HASH from env or prompts securely.
    Pass -EnableMt5Feed to stream real demo market data from services/mt5_gateway (127.0.0.1:8787)
    and auto-enable the live economic calendar feed.
    Pass -EnableCalendarFeed to enable only the live economic calendar feed.
#>
param(
    [switch]$EnableMt5Feed,
    [switch]$EnableMt5DemoExecution,
    [switch]$EnableCalendarFeed
)

$ErrorActionPreference = 'Stop'

# Load non-comment KEY=VALUE pairs from local .env without printing secrets
if (Test-Path '.env') {
    Get-Content '.env' | ForEach-Object {
        $line = $_.Trim()
        if (-not $line -or $line.StartsWith('#')) { return }
        $idx = $line.IndexOf('=')
        if ($idx -lt 1) { return }
        $key = $line.Substring(0, $idx).Trim()
        $val = $line.Substring($idx + 1).Trim().Trim('"').Trim("'")
        if (-not [Environment]::GetEnvironmentVariable($key, 'Process')) {
            [Environment]::SetEnvironmentVariable($key, $val, 'Process')
        }
    }
    Write-Host 'Loaded environment keys from local .env (values hidden).'
}

# Automatically stop any stale listeners on ports 8000 (FastAPI) and 5173 (Vite)
foreach ($port in @(8000, 5173)) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    foreach ($conn in $conns) {
        if ($conn.OwningProcess -gt 0) {
            Write-Host "Stopping existing process on port $port (PID $($conn.OwningProcess))..."
            Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
        }
    }
}

if (-not $env:API_OPERATOR_PASSWORD_HASH) {
    $sec = Read-Host -Prompt 'Enter a temporary local operator password (not saved to disk)' -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try {
        $plain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
        $env:API_OPERATOR_PASSWORD_HASH = $plain | & .venv\Scripts\python -c "import sys; from app.api.auth import hash_password; print(hash_password(sys.stdin.read().strip()))"
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    }
}

if ($EnableMt5DemoExecution) {
    if (-not (Test-Path '.env.risk.local')) {
        throw 'Missing .env.risk.local. Run: .\.venv\Scripts\python.exe -m scripts.provision_mt5_ipc_keys'
    }
    $riskKv = @{}
    Get-Content '.env.risk.local' | ForEach-Object {
        $line = $_.Trim()
        if (-not $line -or $line.StartsWith('#')) { return }
        $idx = $line.IndexOf('=')
        if ($idx -lt 1) { return }
        $riskKv[$line.Substring(0, $idx).Trim()] = $line.Substring($idx + 1).Trim()
    }
    if (-not $riskKv['RISK_SIGNING_PRIVATE_KEY_B64'] -or -not $riskKv['MT5_IPC_AUTH_TOKEN']) {
        throw 'Incomplete .env.risk.local. Re-run: .\.venv\Scripts\python.exe -m scripts.provision_mt5_ipc_keys'
    }
    $env:API_EXECUTION_MODE = 'demo_mt5'
    $env:API_RISK_SIGNING_PRIVATE_KEY_B64 = $riskKv['RISK_SIGNING_PRIVATE_KEY_B64']
    $env:API_MT5_IPC_AUTH_TOKEN = $riskKv['MT5_IPC_AUTH_TOKEN']
    if ($riskKv['MT5_GATEWAY_URL']) {
        $env:API_MT5_GATEWAY_URL = $riskKv['MT5_GATEWAY_URL']
    }
    $EnableMt5Feed = $true
    Write-Host 'DEMO_MT5 execution mode ENABLED via authenticated loopback IPC (values hidden).'
}

if ($EnableMt5Feed) {
    $env:API_MT5_MARKET_FEED_ENABLED = 'true'
    Write-Host 'MT5 Demo market feed ENABLED (expects gateway on http://127.0.0.1:8787).'
    Write-Host 'Start gateway in another shell with: .venv\Scripts\python -m scripts.run_mt5_gateway'
}

if ($EnableMt5Feed -or $EnableCalendarFeed) {
    $env:API_CALENDAR_FEED_ENABLED = 'true'
    Write-Host 'Live Economic Calendar feed ENABLED (HTTPS poll every 15m).'
}

Write-Host 'Starting FastAPI Control Plane on http://127.0.0.1:8000 (DEMO / PAPER ONLY)...'
$api = Start-Process -FilePath '.venv\Scripts\python.exe' `
    -ArgumentList '-m', 'uvicorn', 'app.api.app:create_app', '--factory', '--host', '127.0.0.1', '--port', '8000' `
    -PassThru

Write-Host 'Starting React Dashboard on http://127.0.0.1:5173 ...'
$ui = Start-Process -FilePath 'cmd.exe' `
    -ArgumentList '/c', 'cd frontend && npm run dev' `
    -PassThru

Write-Host ''
Write-Host 'Landing page      : http://127.0.0.1:5173/'
Write-Host 'Sign in / Sign up : http://127.0.0.1:5173/login | /signup'
Write-Host 'Forgot / OTP      : http://127.0.0.1:5173/forgot-password | /verify-otp'
Write-Host 'Dashboard live at : http://127.0.0.1:5173/overview'
Write-Host 'Markets live at   : http://127.0.0.1:5173/markets'
Write-Host 'API docs live at  : http://127.0.0.1:8000/docs'
Write-Host "PIDs -> FastAPI: $($api.Id) | Vite: $($ui.Id)"
