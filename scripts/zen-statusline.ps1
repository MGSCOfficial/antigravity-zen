# zen-statusline.ps1 - Telemetría de Estrés Cognitivo en Vivo v2.0 para Antigravity (PowerShell / Windows)
param()

$rawInput = [Console]::In.ReadToEnd()
if ([string]::IsNullOrWhiteSpace($rawInput)) {
    Write-Host -NoNewline "Zen v2: Inicializando..."
    exit 0
}

try {
    $data = $rawInput | ConvertFrom-Json
} catch {
    Write-Host -NoNewline "Zen v2: Activo"
    exit 0
}

$totalIn = 0
$usedPct = 0.0
$cachePct = $null
if ($data.context_window) {
    if ($null -ne $data.context_window.total_input_tokens) { $totalIn = [int]$data.context_window.total_input_tokens }
    if ($null -ne $data.context_window.used_percentage) { $usedPct = [double]$data.context_window.used_percentage }
    $cu = $data.context_window.current_usage
    if ($cu) {
        $cacheRead = 0
        $freshIn = 0
        $cacheCreate = 0
        if ($null -ne $cu.cache_read_input_tokens) { $cacheRead = [double]$cu.cache_read_input_tokens }
        elseif ($null -ne $cu.cachedContentTokenCount) { $cacheRead = [double]$cu.cachedContentTokenCount }
        if ($null -ne $cu.input_tokens) { $freshIn = [double]$cu.input_tokens }
        elseif ($null -ne $cu.promptTokenCount) { $freshIn = [double]$cu.promptTokenCount }
        if ($null -ne $cu.cache_creation_input_tokens) { $cacheCreate = [double]$cu.cache_creation_input_tokens }

        if ($null -ne $cu.cache_read_input_tokens) {
            $denom = $freshIn + $cacheRead + $cacheCreate
            if ($denom -gt 0) { $cachePct = [Math]::Min(100.0, ($cacheRead / $denom) * 100.0) }
        } elseif ($freshIn -gt 0) {
            $cachePct = [Math]::Min(100.0, ($cacheRead / $freshIn) * 100.0)
        }
    }
}

$modelName = "Model"
$effort = "default"
if ($data.model) {
    if ($data.model.display_name) { $modelName = $data.model.display_name }
    elseif ($data.model.id) { $modelName = $data.model.id }
    if ($data.model.effort) { $effort = $data.model.effort }
}

$state = if ($data.agent_state) { $data.agent_state } else { "idle" }

$runningSubs = 0
if ($data.subagents) {
    foreach ($sub in $data.subagents) {
        if ($sub.status -eq "running") { $runningSubs++ }
    }
}

$metricsFile = ".zen/runtime_metrics.json"
if (-not (Test-Path $metricsFile)) {
    try {
        $gitRoot = (& git rev-parse --show-toplevel 2>$null)
        if ($LASTEXITCODE -eq 0 -and $gitRoot) {
            $candidate = Join-Path $gitRoot.Trim() ".zen/runtime_metrics.json"
            if (Test-Path $candidate) { $metricsFile = $candidate }
        }
    } catch {}
}

$errors = 0
$turns = 0
$csi = $null
$ttlStr = ""
$ESC = [char]27
$GREEN = "$ESC[38;5;114m"
$YELLOW = "$ESC[38;5;221m"
$ORANGE = "$ESC[38;5;209m"
$RED = "$ESC[38;5;203m"
$CYAN = "$ESC[38;5;117m"
$RESET = "$ESC[0m"

if (Test-Path $metricsFile) {
    try {
        $m = Get-Content $metricsFile -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($null -ne $m.consecutive_errors) { $errors = [int]$m.consecutive_errors }
        if ($null -ne $m.invocation_count -and $null -ne $m.last_checkpoint_turn) {
            $turns = [Math]::Max(0, [int]$m.invocation_count - [int]$m.last_checkpoint_turn)
        } elseif ($null -ne $m.invocation_count) {
            $turns = [int]$m.invocation_count
        }
        if ($null -ne $m.csi) { $csi = [int]$m.csi }
        if ($m.last_invocation_epoch -and [double]$m.last_invocation_epoch -gt 0) {
            $nowEpoch = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
            $elapsed = $nowEpoch - [double]$m.last_invocation_epoch
            if ($elapsed -ge 300) {
                $ttlStr = " | ${RED}TTL:EXPIRED${RESET}"
            } else {
                $rem = [int][Math]::Max(0, 300 - $elapsed)
                $ttlColor = if ($rem -lt 60) { $YELLOW } else { $GREEN }
                $ttlStr = " | ${ttlColor}TTL:${rem}s${RESET}"
            }
        }
    } catch {}
}

$tokK = if ($totalIn -gt 0) { "{0:N1}k" -f ($totalIn / 1000.0) } else { "0k" }

# Calibración v2.0 para Gemini 4 / Claude 5.5 (45K / 100K)
if ($totalIn -ge 100000 -or $turns -ge 20 -or $errors -ge 2 -or ($null -ne $csi -and $csi -ge 75)) {
    $badge = "$RED[!] ESTRES CRITICO (>=100K / CONCAT)$RESET"
} elseif ($totalIn -ge 45000 -or $turns -ge 12 -or $errors -eq 1 -or ($null -ne $csi -and $csi -ge 40)) {
    $badge = "$ORANGE[*] TRANSICION >=45K (Checkpoint)$RESET"
} elseif ($totalIn -ge 20000 -or $turns -ge 8) {
    $badge = "$YELLOW[-] DRIFT LEVE$RESET"
} else {
    $badge = "$GREEN[+] ZEN OPTIMO$RESET"
}

$csiStr = if ($null -ne $csi) { " | CSI:$csi" } else { "" }
$cacheStr = if ($null -ne $cachePct) { " | Cache:" + ("{0:N0}%" -f $cachePct) } else { "" }
$errStr = if ($errors -gt 0) { " | $RED! Err:$errors$RESET" } else { "" }
$subStr = if ($runningSubs -gt 0) { " | Subs:$runningSubs" } else { "" }

$costStr = ""
if ($data.cost -and $null -ne $data.cost.total_cost_usd) {
    $costStr = " | $" + ("{0:N3}" -f [double]$data.cost.total_cost_usd)
}

$pctStr = "{0:N1}%" -f $usedPct
$line = "$badge | $CYAN$modelName ($effort)$RESET | Tok:$tokK ($pctStr)$cacheStr$ttlStr$csiStr | Turnos:$turns$errStr$subStr$costStr | [$state]"
Write-Host -NoNewline $line
