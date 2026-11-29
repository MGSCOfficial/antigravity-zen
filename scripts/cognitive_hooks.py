#!/usr/bin/env python3
"""
cognitive_hooks.py - Gobernador Determinista de Ciclo de Vida para Google Antigravity (v2.0).
Calibrado para Familia Gemini 4 (Hydrogen, Neon, Carbon), Claude 4.6/5.5 y satélites DeepSeek.
"""

from __future__ import annotations
import json, os, re, sys, time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdin.reconfigure(encoding="utf-8")
except Exception:
    pass

ZEN_DIR = Path(".zen")
STATE_FILE = ZEN_DIR / "state.json"
HANDOFF_FILE = ZEN_DIR / "handoff.md"
METRICS_FILE = ZEN_DIR / "runtime_metrics.json"

TTL_CLIFF_SECONDS = 300.0

STRESS_TRIGGER_WORDS = re.compile(
    r"\b(wrong again|still broken|you broke|stop hallucinating|urgent|wtf|stupid|"
    r"otra vez mal|sigue roto|no funciona|deja de inventar|urgente|error tras error)\b",
    re.IGNORECASE,
)

SAFE_TOOLS = {
    "read_file", "view_file", "grep_search", "find_by_name", "invoke_subagent",
    "define_subagent", "manage_subagents", "send_message", "list_resources",
    "read_resource", "ask_question", "search_web", "search_marketplace",
    "list_plugin_accounts", "manage_task", "schedule", "update_focus", "update_steps",
}

WRITE_TOOLS = {
    "write_file",
    "edit_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
}

MCP_SCHEMA_ERROR_PAT = re.compile(
    r"(additionalproperties|schema|invalid[_\s-]?argument|must be object|expected object|"
    r"not enabled for server|validation failed|nested)",
    re.IGNORECASE,
)


def find_project_root(payload: Optional[Dict[str, Any]] = None) -> Path:
    """Descubre dinámicamente la raíz del proyecto para aislamiento estricto por proyecto."""
    env_root = os.environ.get("ZEN_PROJECT_DIR") or os.environ.get("ZEN_ROOT")
    if env_root:
        p = Path(env_root).resolve()
        if p.exists() and p.is_dir():
            return p

    start_path: Optional[Path] = None
    if payload:
        ws = payload.get("workspaceRoot") or payload.get("cwd") or payload.get("workspace_path")
        if not ws and payload.get("workspacePaths"):
            paths = payload.get("workspacePaths")
            if isinstance(paths, list) and len(paths) > 0:
                ws = paths[0]
        if ws:
            p = Path(ws).resolve()
            if p.exists():
                start_path = p

    curr = (start_path or Path.cwd()).resolve()
    root_markers = [
        ".git", ".zen", "pyproject.toml", "package.json",
        "Cargo.toml", "go.mod", "pom.xml", "CMakeLists.txt",
        "requirements.txt",
    ]
    for parent in [curr] + list(curr.parents):
        for marker in root_markers:
            if (parent / marker).exists():
                return parent
    return curr


def resolve_zen_paths(payload: Optional[Dict[str, Any]] = None) -> Path:
    """Sincroniza STATE_FILE, HANDOFF_FILE y METRICS_FILE bajo la raíz del proyecto activo."""
    global ZEN_DIR, STATE_FILE, HANDOFF_FILE, METRICS_FILE
    if not ZEN_DIR.is_absolute():
        root = find_project_root(payload)
        effective_dir = root / ZEN_DIR.name
    else:
        effective_dir = ZEN_DIR

    STATE_FILE = effective_dir / "state.json"
    HANDOFF_FILE = effective_dir / "handoff.md"
    METRICS_FILE = effective_dir / "runtime_metrics.json"
    return effective_dir


def load_metrics(conversation_id: str = "default", payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    target_dir = resolve_zen_paths(payload)
    target_dir.mkdir(parents=True, exist_ok=True)
    default_m: Dict[str, Any] = {
        "conversation_id": conversation_id,
        "invocation_count": 0,
        "consecutive_errors": 0,
        "code_modified_since_test": False,
        "last_checkpoint_turn": 0,
        "stop_continuations": 0,
        "direct_reads_count": 0,
        "csi": 0,
        "last_model_name": "",
        "last_invocation_epoch": 0.0,
        "trailing_colon_retries": 0,
        "post_invocation_continuations": 0,
        "last_tool_name": "",
        "last_tool_error_name": "",
        "last_tool_error_msg": "",
    }
    if METRICS_FILE.exists():
        try:
            data = json.loads(METRICS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {**default_m, **data}
        except Exception:
            pass
    return default_m


def save_metrics(metrics: Dict[str, Any], payload: Optional[Dict[str, Any]] = None) -> None:
    target_dir = resolve_zen_paths(payload)
    target_dir.mkdir(parents=True, exist_ok=True)
    METRICS_FILE.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")


def _build_system_message(text: str, source: str, **extra_meta: Any) -> Dict[str, Any]:
    meta: Dict[str, Any] = {"source": source, "version": "2.0"}
    meta.update(extra_meta)
    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": text,
                    "metadata": meta,
                }
            }
        ]
    }


def _extract_target_path(args: Dict[str, Any]) -> str:
    for key in ("Path", "path", "TargetFile", "FilePath", "file_path", "target_file"):
        val = args.get(key)
        if val:
            return str(val)
    return ""


def _is_protected_zen_state_path(fpath: str) -> bool:
    if not fpath:
        return False
    norm = fpath.replace("\\", "/").strip().lower()
    return (
        norm.endswith("/.zen/state.json")
        or norm == ".zen/state.json"
        or norm.endswith("/.zen/runtime_metrics.json")
        or norm == ".zen/runtime_metrics.json"
    )


def _model_playbook_directive(model_lower: str) -> str:
    if "claude" in model_lower:
        return (
            "3. PROTOCOLO CLAUDE (EXTRACCIÓN LITERAL): Cita textualmente (verbatim) entre comillas "
            "las 3 a 5 líneas exactas de código o test conflictivas antes de razonar para evitar abstención y complacencia."
        )
    if "carbon" in model_lower:
        return (
            "3. PROTOCOLO GEMINI 4 CARBON (RIGOR PROFUNDO): Mantén separación estricta entre "
            "'verified_user_constraints' y 'active_hypothesis'. No omitas casos de borde ni suprimas evidencia contradictoria."
        )
    if "neon" in model_lower:
        return (
            "3. PROTOCOLO GEMINI 4 NEON (PRECISIÓN EQUILIBRADA): Preserva pasos atómicos, verifica precondiciones reales "
            "antes de editar y no asumas esquemas MCP lazy sin leer su JSON."
        )
    if "hydrogen" in model_lower:
        return (
            "3. PROTOCOLO GEMINI 4 HYDROGEN (ALTA VELOCIDAD CONTROLADA): No saltes precondiciones ni emitas texto antes de "
            "'ask_question'; si el problema supera 45K tokens o acumula fallos, compacta con 'zen checkpoint' o escala auditoría."
        )
    if "argon" in model_lower or "3.8" in model_lower:
        return (
            "3. PROTOCOLO GEMINI (TRANSICIÓN 3.8/Argon): Preserva intacta la secuencia thought_signature, "
            "calibra el foco estricto <45K tokens y migra progresivamente los playbooks activos hacia la tríada Gemini 4."
        )
    return (
        "3. PROTOCOLO GEMINI (CONTINUIDAD Y PRECISIÓN): No omitas precondiciones por impaciencia. "
        "Preserva intacta la secuencia thought_signature y lee el esquema JSON real antes de llamar MCPs lazy."
    )


def handle_session_start(payload: Dict[str, Any]) -> Dict[str, Any]:
    resolve_zen_paths(payload)
    conv_id = str(payload.get("conversationId", "default"))
    metrics = load_metrics(conv_id, payload)
    raw_model = str(payload.get("modelName", "")).strip()
    if raw_model and not metrics.get("last_model_name"):
        metrics["last_model_name"] = raw_model
    save_metrics(metrics, payload)

    if HANDOFF_FILE.exists():
        try:
            handoff_text = HANDOFF_FILE.read_text(encoding="utf-8").strip()
            if handoff_text:
                msg = (
                    "[ANTIGRAVITY-ZEN SESSION HANDOFF RESTORED] (v2.0)\n"
                    "Se ha restaurado el estado limpio consolidado (CONCAT) de la sesión previa. "
                    "Toma una respiración analítica profunda, adopta la perspectiva objetiva de "
                    "'El Arquitecto Auditor', respeta estrictamente 'verified_user_constraints' y "
                    "continúa por el siguiente objetivo atómico pendiente:\n\n"
                    + handoff_text
                )
                return _build_system_message(msg, "antigravity-zen-handoff")
        except Exception:
            pass
    return {}


def handle_pre_invocation(payload: Dict[str, Any]) -> Dict[str, Any]:
    resolve_zen_paths(payload)
    conv_id = str(payload.get("conversationId", "default"))
    raw_model = str(payload.get("modelName", "")).strip()
    model_lower = raw_model.lower()
    invocation_num = int(payload.get("invocationNum", 0))
    last_user_input = str(payload.get("lastUserInput", ""))

    metrics = load_metrics(conv_id, payload)
    now = time.time()
    prev_epoch = float(metrics.get("last_invocation_epoch") or 0.0)
    elapsed_s = (now - prev_epoch) if prev_epoch > 0 else 0.0
    ttl_cliff_hit = prev_epoch > 0 and elapsed_s >= TTL_CLIFF_SECONDS

    prev_model = str(metrics.get("last_model_name", "")).strip()
    effort_shift = bool(prev_model and raw_model and prev_model.lower() != model_lower)

    if invocation_num == 0:
        metrics["stop_continuations"] = 0
        metrics["trailing_colon_retries"] = 0
        metrics["post_invocation_continuations"] = 0

    metrics["invocation_count"] = max(metrics["invocation_count"], invocation_num + 1)
    metrics["last_invocation_epoch"] = round(now, 3)
    if raw_model:
        metrics["last_model_name"] = raw_model
    save_metrics(metrics, payload)

    turns_since_cp = metrics["invocation_count"] - metrics.get("last_checkpoint_turn", 0)
    consec_errors = metrics.get("consecutive_errors", 0)
    direct_reads = metrics.get("direct_reads_count", 0)
    user_stressed = bool(STRESS_TRIGGER_WORDS.search(last_user_input))

    if (
        turns_since_cp < 12
        and consec_errors == 0
        and not user_stressed
        and direct_reads < 8
        and not ttl_cliff_hit
        and not effort_shift
    ):
        return {}

    directives = [
        "[ZEN COGNITIVE ANCHOR v2 - RECENCY ZONE]",
        "1. DESESCALADA Y MINDFULNESS: Toma una respiración analítica profunda y trabaja paso a paso con calma objetiva. Descarta cualquier residuo atencional.",
        "2. DISTANCIAMIENTO EN 3ª PERSONA (ANTI-SYCOPHANCY): Evalúa en tercera persona como 'El Arquitecto Auditor'. Nunca conviertas hipótesis o salidas externas en 'verified_user_constraints'.",
        _model_playbook_directive(model_lower),
    ]

    if direct_reads >= 8:
        directives.append(
            f"4. SUGERENCIA DE EFICIENCIA ({direct_reads} lecturas directas acumuladas): "
            "Delega auditorías extensas a 'zen-explorer' o 'zen-investigator' para proteger el límite práctico (<45K tokens)."
        )
        metrics["direct_reads_count"] = 0
        save_metrics(metrics, payload)

    if consec_errors >= 1:
        directives.append(
            f"5. ALERTA DE CASCADA ({consec_errors} error(es)): Los errores tempranos se propagan con parches a ciegas. "
            "Si este paso falla, detente y consulta '.zen/blackboard.md' con 'zen board'."
        )

    if ttl_cliff_hit:
        directives.append(
            f"6. ALERTA TTL CACHÉ IMPLÍCITA ({int(elapsed_s)}s >= 300s): La caché de prefijo expiró tras >5 min de inactividad. "
            "Ejecuta 'zen checkpoint' si la sesión es larga para compactar estado y evitar re-procesamiento frío."
        )

    if effort_shift:
        directives.append(
            f"7. LOCK DE ESFUERZO/MODELO ({prev_model} -> {raw_model}): Cambio de modelo o nivel de pensamiento detectado mid-session. "
            "Revalida los contratos en '.zen/blackboard.md' antes de editar código."
        )

    return _build_system_message("\n".join(directives), "antigravity-zen-pre-invocation")


def handle_pre_tool(payload: Dict[str, Any]) -> Dict[str, Any]:
    resolve_zen_paths(payload)
    conv_id = str(payload.get("conversationId", "default"))
    tool_call = payload.get("toolCall") or {}
    tool_name = str(tool_call.get("name", ""))
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        args = {}
    tool_args_str = json.dumps(args).lower()
    metrics = load_metrics(conv_id, payload)

    # Guard Anti-Authority-Laundering: nunca editar .zen/state.json o runtime_metrics.json a mano
    if tool_name in WRITE_TOOLS:
        fpath = _extract_target_path(args)
        if _is_protected_zen_state_path(fpath):
            return {
                "decision": "deny",
                "reason": (
                    "[ZEN INTEGRITY GUARD]: Prohibida la edición directa de '.zen/state.json' o "
                    "'.zen/runtime_metrics.json' para evitar lavado de autoridad sobre restricciones del usuario. "
                    "Usa el CLI oficial 'zen.py board' o 'zen.py checkpoint'."
                ),
            }

    if tool_name in SAFE_TOOLS or "zen.py" in tool_args_str:
        return {"decision": "allow"}

    # Cortafuegos activo al 2º error consecutivo
    if metrics.get("consecutive_errors", 0) >= 2:
        return {
            "decision": "deny",
            "reason": (
                "[ZEN CIRCUIT BREAKER ACTIVADO]: Has acumulado 2 fallos consecutivos de herramientas. "
                "Para evitar una cascada de errores, tienes bloqueadas las herramientas de modificación a ciegas. "
                "Acción obligatoria: (1) Consulta la pizarra con 'zen board', o "
                "(2) Delega el diagnóstico a 'zen-investigator' con 'invoke_subagent'."
            ),
        }
    return {"decision": "allow"}


def handle_post_tool(payload: Dict[str, Any]) -> Dict[str, Any]:
    resolve_zen_paths(payload)
    conv_id = str(payload.get("conversationId", "default"))
    tool_call = payload.get("toolCall") or {}
    tool_name = str(tool_call.get("name", ""))
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        args = {}
    tool_args_str = json.dumps(args).lower()
    error_msg = str(payload.get("error") or "").strip()

    metrics = load_metrics(conv_id, payload)
    metrics["last_tool_name"] = tool_name

    if error_msg:
        metrics["consecutive_errors"] = metrics.get("consecutive_errors", 0) + 1
        metrics["last_tool_error_name"] = tool_name
        metrics["last_tool_error_msg"] = error_msg[:400]
    else:
        if "zen.py" not in tool_args_str:
            metrics["consecutive_errors"] = 0
            metrics["last_tool_error_name"] = ""
            metrics["last_tool_error_msg"] = ""

    if tool_name in ("read_file", "view_file"):
        metrics["direct_reads_count"] = metrics.get("direct_reads_count", 0) + 1
    elif tool_name == "invoke_subagent":
        metrics["direct_reads_count"] = 0

    if tool_name in WRITE_TOOLS:
        fpath = _extract_target_path(args).lower()
        is_doc = fpath.endswith((".md", ".txt", ".json", ".log")) or "\\brain\\" in fpath or "/brain/" in fpath
        if not is_doc:
            metrics["code_modified_since_test"] = True
    elif tool_name == "run_command" and not error_msg:
        test_indicators = [
            "test", "pytest", "jest", "vitest", "cargo", "go test",
            "lint", "check", "unittest", "node --test", "ruff", "mypy", "tsc",
        ]
        if any(k in tool_args_str for k in test_indicators):
            metrics["code_modified_since_test"] = False

    save_metrics(metrics, payload)
    return {}


def _inspect_recent_transcript_for_post_invocation(payload: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Detecta de forma determinista el bug de texto introductorio acabado en ':' junto a ask_question
    o texto truncado acabado en ':' sin progreso final.
    Retorna (detected, reason_key).
    """
    direct_text = str(payload.get("responseText") or payload.get("lastModelResponse") or "").rstrip()
    direct_tools = payload.get("toolCalls") or []
    if direct_text.endswith(":"):
        has_ask = any(
            isinstance(tc, dict) and str(tc.get("name", "")) == "ask_question"
            for tc in (direct_tools if isinstance(direct_tools, list) else [])
        )
        return True, ("ask_question_colon" if has_ask else "trailing_colon")

    tpath_raw = payload.get("transcriptPath")
    if not tpath_raw:
        return False, ""
    tpath = Path(str(tpath_raw))
    if not tpath.exists() or not tpath.is_file():
        return False, ""

    try:
        size = tpath.stat().st_size
        with tpath.open("rb") as f:
            if size > 16384:
                f.seek(size - 16384)
            tail_lines = f.read().decode("utf-8", errors="replace").splitlines()
    except Exception:
        return False, ""

    last_model_entry: Optional[Dict[str, Any]] = None
    for raw in reversed(tail_lines):
        raw_s = raw.strip()
        if not raw_s:
            continue
        try:
            obj = json.loads(raw_s)
        except Exception:
            continue
        if isinstance(obj, dict):
            role = str(obj.get("role", obj.get("type", ""))).lower()
            if "assistant" in role or "model" in role or "planner_response" in role:
                last_model_entry = obj
                break

    if not last_model_entry:
        return False, ""

    serialized = json.dumps(last_model_entry, ensure_ascii=False)
    has_ask_q = "ask_question" in serialized
    text_candidates: List[str] = []
    for k in ("text", "response", "content", "message"):
        val = last_model_entry.get(k)
        if isinstance(val, str):
            text_candidates.append(val)
    if not text_candidates:
        pr = last_model_entry.get("plannerResponse") or last_model_entry.get("planner_response")
        if isinstance(pr, dict) and isinstance(pr.get("response"), str):
            text_candidates.append(pr["response"])

    for txt in text_candidates:
        if txt.rstrip().endswith(":"):
            return True, ("ask_question_colon" if has_ask_q else "trailing_colon")

    return False, ""


def handle_post_invocation(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Hook PostInvocation (v2.0): utiliza terminationBehavior='force_continue' con tope anti-bucle
    para rescatar fallos típicos de Gemini 4 (texto acabado en ':' antes de ask_question y
    errores de esquemas anidados en MCP lazy).
    """
    resolve_zen_paths(payload)
    conv_id = str(payload.get("conversationId", "default"))
    metrics = load_metrics(conv_id, payload)
    metrics["last_invocation_epoch"] = round(time.time(), 3)

    last_err_tool = str(metrics.get("last_tool_error_name", ""))
    last_err_msg = str(metrics.get("last_tool_error_msg", ""))

    # 1. Rescate de errores de esquema en MCP lazy (ej. call_mcp_tool o herramientas mcp_* con objeto anidado sin validar)
    is_mcp_tool = last_err_tool == "call_mcp_tool" or last_err_tool.startswith("mcp_")
    if (
        metrics.get("post_invocation_continuations", 0) < 1
        and is_mcp_tool
        and (last_err_tool == "call_mcp_tool" or (last_err_msg and MCP_SCHEMA_ERROR_PAT.search(last_err_msg)))
    ):
        metrics["post_invocation_continuations"] = metrics.get("post_invocation_continuations", 0) + 1
        save_metrics(metrics, payload)
        out = _build_system_message(
            "[ZEN POST-INVOCATION GUARD: LAZY-MCP SCHEMA RESCUE]\n"
            f"La última llamada ({last_err_tool or 'MCP'}) falló por esquema o argumento inválido. "
            "Lee primero el JSON exacto en '<appDataDir>/mcp/<serverName>/<toolName>.json' con 'read_file' "
            "antes de reintentar.",
            "antigravity-zen-post-invocation",
            rule="lazy-mcp-schema",
        )
        out["terminationBehavior"] = "force_continue"
        return out

    # 2. Rescate Zero-Text / Trailing-Colon en ask_question o pausas prematuras
    colon_hit, reason_key = _inspect_recent_transcript_for_post_invocation(payload)
    if colon_hit and metrics.get("trailing_colon_retries", 0) < 1:
        metrics["trailing_colon_retries"] = metrics.get("trailing_colon_retries", 0) + 1
        save_metrics(metrics, payload)
        out = _build_system_message(
            "[ZEN POST-INVOCATION GUARD: ZERO-TEXT / TRAILING-COLON RESCUE]\n"
            f"Detección ({reason_key}): Tu salida anterior terminó con ':' o incluyó prosa introductoria junto a 'ask_question'. "
            "Regla Gemini 4: completa inmediatamente la acción pendiente sin prosa introductoria.",
            "antigravity-zen-post-invocation",
            rule=reason_key,
        )
        out["terminationBehavior"] = "force_continue"
        return out

    save_metrics(metrics, payload)
    return {}


def handle_stop_gate(payload: Dict[str, Any]) -> Dict[str, Any]:
    resolve_zen_paths(payload)
    conv_id = str(payload.get("conversationId", "default"))
    reason = str(payload.get("terminationReason", ""))
    fully_idle = bool(payload.get("fullyIdle", True))
    continuation_active = bool(payload.get("continuationActive", False))
    metrics = load_metrics(conv_id, payload)

    if (
        not continuation_active
        and reason in ("NO_TOOL_CALL", "model_stop", "")
        and fully_idle
        and metrics.get("code_modified_since_test", False)
        and metrics.get("stop_continuations", 0) < 1
    ):
        metrics["stop_continuations"] = metrics.get("stop_continuations", 0) + 1
        save_metrics(metrics, payload)
        return {
            "decision": "continue",
            "reason": (
                "[ZEN ANTI-CEREMONIALIZATION GATE]: Modificaste archivos de código pero no ejecutaste "
                "ningún comando de prueba posterior. Corre las pruebas de tu stack o guarda el checkpoint "
                "con 'zen checkpoint' antes de cerrar el turno."
            ),
        }

    metrics["stop_continuations"] = 0
    save_metrics(metrics, payload)
    return {"decision": "allow_stop"}


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    raw_input = sys.stdin.read().strip()
    payload: Dict[str, Any] = {}
    if raw_input:
        try:
            loaded = json.loads(raw_input)
            if isinstance(loaded, dict):
                payload = loaded
        except Exception:
            payload = {}

    if mode == "session-start":
        out = handle_session_start(payload)
    elif mode == "pre-invocation":
        out = handle_pre_invocation(payload)
    elif mode == "pre-tool":
        out = handle_pre_tool(payload)
    elif mode == "post-tool":
        out = handle_post_tool(payload)
    elif mode == "post-invocation":
        out = handle_post_invocation(payload)
    elif mode == "stop-gate":
        out = handle_stop_gate(payload)
    else:
        out = {}

    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    sys.stdout.flush()


if __name__ == "__main__":
    main()
