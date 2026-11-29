#!/usr/bin/env bash
# zen-statusline.sh - Telemetría de Estrés Cognitivo en Vivo v2.0 para Antigravity CLI (Bash)
# Recibe el payload JSON de estado por stdin y renderiza el indicador CSI (45K/100K + Cache + TTL 300s).

payload="$(cat)"
if [ -z "$payload" ]; then
    echo -n "Zen v2: Inicializando..."
    exit 0
fi

PY_BIN="$(command -v python3 || command -v python || true)"
if [ -z "$PY_BIN" ]; then
    echo -n "Zen v2: Activo (python no disponible)"
    exit 0
fi

printf '%s' "$payload" | "$PY_BIN" -c '
import json, subprocess, sys, time
from pathlib import Path

try:
    data = json.loads(sys.stdin.read())
except Exception:
    print("Zen v2: Activo", end="")
    sys.exit(0)

cw = data.get("context_window") or {}
total_in = int(cw.get("total_input_tokens") or 0)
used_pct = float(cw.get("used_percentage") or 0.0)

cache_pct = None
cu = cw.get("current_usage") or {}
if isinstance(cu, dict) and cu:
    if cu.get("cache_read_input_tokens") is not None:
        cr = float(cu.get("cache_read_input_tokens") or 0)
        fi = float(cu.get("input_tokens") or 0)
        cc = float(cu.get("cache_creation_input_tokens") or 0)
        denom = fi + cr + cc
        if denom > 0:
            cache_pct = min(100.0, (cr / denom) * 100.0)
    elif cu.get("cachedContentTokenCount") is not None:
        cr = float(cu.get("cachedContentTokenCount") or 0)
        fi = float(cu.get("promptTokenCount") or total_in or 0)
        if fi > 0:
            cache_pct = min(100.0, (cr / fi) * 100.0)

model_obj = data.get("model") or {}
model_name = model_obj.get("display_name") or model_obj.get("id") or "Model"
effort = model_obj.get("effort") or "default"
state = data.get("agent_state") or "idle"

subagents = data.get("subagents") or []
running_subs = sum(1 for s in subagents if isinstance(s, dict) and s.get("status") == "running")

m_file = Path(".zen/runtime_metrics.json")
if not m_file.exists():
    try:
        git_root = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"], stderr=subprocess.DEVNULL, text=True, timeout=2
        ).strip()
        if git_root:
            cand = Path(git_root) / ".zen" / "runtime_metrics.json"
            if cand.exists():
                m_file = cand
    except Exception:
        pass

GREEN = "\033[38;5;114m"
YELLOW = "\033[38;5;221m"
ORANGE = "\033[38;5;209m"
RED = "\033[38;5;203m"
CYAN = "\033[38;5;117m"
RESET = "\033[0m"

errors = 0
turns = 0
csi = None
ttl_str = ""
if m_file.exists():
    try:
        m = json.loads(m_file.read_text(encoding="utf-8"))
        errors = int(m.get("consecutive_errors", 0))
        turns = max(0, int(m.get("invocation_count", 0)) - int(m.get("last_checkpoint_turn", 0)))
        if m.get("csi") is not None:
            csi = int(m["csi"])
        last_ep = float(m.get("last_invocation_epoch") or 0.0)
        if last_ep > 0:
            elapsed = time.time() - last_ep
            if elapsed >= 300.0:
                ttl_str = f" | {RED}TTL:EXPIRED{RESET}"
            else:
                rem = int(max(0.0, 300.0 - elapsed))
                ttl_col = YELLOW if rem < 60 else GREEN
                ttl_str = f" | {ttl_col}TTL:{rem}s{RESET}"
    except Exception:
        pass

tok_k = f"{total_in/1000:.1f}k" if total_in > 0 else "0k"

if total_in >= 100000 or turns >= 20 or errors >= 2 or (csi is not None and csi >= 75):
    badge = f"{RED}[!] ESTRES CRITICO (>=100K / CONCAT){RESET}"
elif total_in >= 45000 or turns >= 12 or errors == 1 or (csi is not None and csi >= 40):
    badge = f"{ORANGE}[*] TRANSICION >=45K (Checkpoint){RESET}"
elif total_in >= 20000 or turns >= 8:
    badge = f"{YELLOW}[-] DRIFT LEVE{RESET}"
else:
    badge = f"{GREEN}[+] ZEN OPTIMO{RESET}"

csi_str = f" | CSI:{csi}" if csi is not None else ""
cache_str = f" | Cache:{cache_pct:.0f}%" if cache_pct is not None else ""
err_str = f" | {RED}! Err:{errors}{RESET}" if errors > 0 else ""
sub_str = f" | Subs:{running_subs}" if running_subs > 0 else ""

cost_obj = data.get("cost") or {}
cost_val = cost_obj.get("total_cost_usd") if isinstance(cost_obj, dict) else None
cost_str = f" | ${float(cost_val):.3f}" if cost_val is not None else ""

print(f"{badge} | {CYAN}{model_name} ({effort}){RESET} | Tok:{tok_k} ({used_pct:.1f}%){cache_str}{ttl_str}{csi_str} | Turnos:{turns}{err_str}{sub_str}{cost_str} | [{state}]", end="")
'