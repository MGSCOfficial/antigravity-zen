#!/usr/bin/env python3
"""
test_zen.py - Suite Completa de Pruebas Automatizadas para antigravity-zen v2.0.
Valida el motor zen.py (CSI v2.0 45K/100K, telemetría Gemini 4, separación de autoridad,
compactación Git), aislamiento de proyectos y los 6 Lifecycle Hooks de cognitive_hooks.py.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import zen
import cognitive_hooks


class TestZenSuite(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="zen_test_")
        self.old_cwd = os.getcwd()
        os.chdir(self.test_dir)

        self.zen_dir = Path(".zen")
        self.zen_dir.mkdir(parents=True, exist_ok=True)
        zen.ZEN_DIR = self.zen_dir
        zen.STATE_FILE = self.zen_dir / "state.json"
        zen.BLACKBOARD_FILE = self.zen_dir / "blackboard.md"
        zen.HANDOFF_FILE = self.zen_dir / "handoff.md"
        zen.METRICS_FILE = self.zen_dir / "runtime_metrics.json"
        zen.GRAPH_FILE = self.zen_dir / "knowledge_graph.json"

        cognitive_hooks.ZEN_DIR = self.zen_dir
        cognitive_hooks.STATE_FILE = self.zen_dir / "state.json"
        cognitive_hooks.HANDOFF_FILE = self.zen_dir / "handoff.md"
        cognitive_hooks.METRICS_FILE = self.zen_dir / "runtime_metrics.json"

    def tearDown(self):
        os.chdir(self.old_cwd)
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_compute_csi_thresholds_gemini4(self):
        """Verifica la calibración CSI v2.0 (45K/100K) para Familia Gemini 4."""
        stats_opt = {
            "estimated_tokens": 5000,
            "turns": 2,
            "consecutive_errors": 0,
            "total_chars": 20000,
            "tool_result_chars": 1000,
        }
        csi, status = zen.compute_csi(stats_opt)
        self.assertLess(csi, 20)
        self.assertIn("ÓPTIMO", status)

        stats_drift = {
            "estimated_tokens": 50000,
            "turns": 14,
            "consecutive_errors": 0,
            "total_chars": 200000,
            "tool_result_chars": 30000,
        }
        csi, status = zen.compute_csi(stats_drift)
        self.assertTrue(20 <= csi < 40)
        self.assertIn("LEVE", status)

        stats_rot = {
            "estimated_tokens": 90000,
            "turns": 19,
            "consecutive_errors": 0,
            "total_chars": 360000,
            "tool_result_chars": 50000,
        }
        csi, status = zen.compute_csi(stats_rot)
        self.assertTrue(40 <= csi < 75)
        self.assertIn("Context Rot", status)

        stats_crit = {
            "estimated_tokens": 150000,
            "turns": 26,
            "consecutive_errors": 2,
            "total_chars": 600000,
            "tool_result_chars": 400000,
        }
        csi, status = zen.compute_csi(stats_crit)
        self.assertGreaterEqual(csi, 75)
        self.assertIn("CRÍTICO", status)

        # Penalización adicional por cambios de esfuerzo/pensamiento y pasos zero-thought
        stats_switch = {
            "estimated_tokens": 48000,
            "turns": 10,
            "consecutive_errors": 0,
            "total_chars": 192000,
            "tool_result_chars": 20000,
            "tool_calls": 6,
            "thought_switch_markers": 3,
            "tool_step_zero_thought_rate": 80.0,
        }
        csi_sw, _ = zen.compute_csi(stats_switch)
        self.assertEqual(csi_sw, 32)  # 16 (>=45K) + 8 (switch) + 8 (zero-thought)

    def test_board_lifecycle_and_authority_separation(self):
        """Valida Pizarra Dinámica y separación Anti-Authority-Laundering."""
        class MockArgs:
            show = False
            goal = "Construir motor de trading cuántico"
            target = "Implementar parser FIX v4.4"
            preconditions = "Protocolo socket TCP activo"
            verification_cmd = "pytest tests/test_fix.py"
            add_invariant = "Cero excepciones no tipadas; Latencia < 5ms"
            add_constraint = "Prohibido cambiar esquema binario v1"
            hypothesis = "Fallo causado por buffer circular corto"
            untrusted = "Subagente observó timeout esporádico en dev"
            add_task = "Conexión SSL; Heartbeat 30s; Parser FIX"
            complete_task = "Conexión SSL"
            evidence = "pytest tests/test_ssl.py (exit code 0)"
            add_blocker = "Desconexión aleatoria en socket mock"
            clear_blockers = False
            add_dead_end = None

        zen.cmd_board(MockArgs())

        self.assertTrue(zen.STATE_FILE.exists())
        self.assertTrue(zen.BLACKBOARD_FILE.exists())

        state = zen.load_state()
        self.assertEqual(state["project_goal"], "Construir motor de trading cuántico")
        self.assertEqual(state["verified_user_constraints"], ["Prohibido cambiar esquema binario v1"])
        self.assertEqual(state["active_hypothesis"], "Fallo causado por buffer circular corto")
        self.assertEqual(len(state["untrusted_observations"]), 1)

        bb_text = zen.BLACKBOARD_FILE.read_text(encoding="utf-8")
        self.assertIn("ZEN DYNAMIC BLACKBOARD", bb_text)
        self.assertIn("🎯 **Implementar parser FIX v4.4**", bb_text)
        self.assertIn("[VERIFIED_CONSTRAINT] Prohibido cambiar esquema binario v1", bb_text)
        self.assertIn("Fallo causado por buffer circular corto", bb_text)
        self.assertIn("[UNTRUSTED] Subagente observó timeout esporádico en dev", bb_text)

    def test_checkpoint_and_handoff_concat(self):
        """Valida el protocolo CONCAT y la generación de handoff ultracompacto (<1600 chars)."""
        class MockArgs:
            goal = "API REST de autenticación OAuth2"
            completed = "Endpoints /token y /auth"
            next_step = "Implementar Refresh Token rotation"
            evidence = "go test ./auth/... -v"
            blockers = "Validación de firma JWT asimétrica pendiente"
            dead_end = None
            hypothesis = "Posible skew de reloj NTP"
            untrusted = "Log CI reporta 401"

        zen.cmd_checkpoint(MockArgs())

        self.assertTrue(zen.HANDOFF_FILE.exists())
        handoff_text = zen.HANDOFF_FILE.read_text(encoding="utf-8")

        self.assertIn("ZEN CONTEXT HANDOFF (SINGLE-BLOCK CONCAT SPECIFICATION)", handoff_text)
        self.assertIn("- [x] Endpoints /token y /auth", handoff_text)
        self.assertIn("- [ ] Implementar Refresh Token rotation", handoff_text)
        self.assertIn("- [!] Validación de firma JWT asimétrica pendiente", handoff_text)
        self.assertIn("[HYPOTHESIS - UNVERIFIED]", handoff_text)
        self.assertIn("[UNTRUSTED]", handoff_text)
        self.assertLess(len(handoff_text), 1600)

    def test_knowledge_graph_memory(self):
        """Valida registro y consulta del grafo causal."""
        class MockAddArgs:
            mem_command = "add"
            subject = "PostgreSQL"
            predicate = "seleccionado_sobre"
            object = "MongoDB"
            why = "Requerimiento estricto de transacciones ACID"

        zen.cmd_memory(MockAddArgs())
        kg = zen.load_knowledge_graph()
        self.assertEqual(len(kg), 1)
        self.assertEqual(kg[0]["subject"], "PostgreSQL")

        class MockQueryArgs:
            mem_command = "query"
            term = "PostgreSQL"

        zen.cmd_memory(MockQueryArgs())

    def test_hooks_session_start(self):
        """Valida que SessionStart inyecte el handoff vía systemMessage oficial."""
        zen.HANDOFF_FILE.write_text("# Test Handoff\n- [x] Feature 1", encoding="utf-8")

        out = cognitive_hooks.handle_session_start({"conversationId": "test_conv_123"})
        self.assertIn("injectSteps", out)
        step = out["injectSteps"][0]
        self.assertNotIn("ephemeralMessage", step)
        sys_msg = step["systemMessage"]["systemMessage"]
        self.assertIn("[ANTIGRAVITY-ZEN SESSION HANDOFF RESTORED]", sys_msg)
        self.assertIn("# Test Handoff", sys_msg)

    def test_hooks_pre_invocation_v2(self):
        """Valida systemMessage (sin ephemeralMessage), playbooks Gemini 4, Effort-Lock y TTL 300s."""
        # 1. Turno limpio inicial -> {}
        out_clean = cognitive_hooks.handle_pre_invocation({
            "conversationId": "conv_pre",
            "modelName": "gemini-4-hydrogen",
            "invocationNum": 1,
            "lastUserInput": "Crea la función sumar",
        })
        self.assertEqual(out_clean, {})

        # 2. Estrés -> systemMessage con protocolo Hydrogen
        out_stressed = cognitive_hooks.handle_pre_invocation({
            "conversationId": "conv_pre",
            "modelName": "gemini-4-hydrogen",
            "invocationNum": 2,
            "lastUserInput": "WTF sigue roto, otra vez mal!",
        })
        step = out_stressed["injectSteps"][0]
        self.assertNotIn("ephemeralMessage", step)
        msg = step["systemMessage"]["systemMessage"]
        self.assertIn("DESESCALADA Y MINDFULNESS", msg)
        self.assertIn("PROTOCOLO GEMINI 4 HYDROGEN", msg)

        # 3. Cambio de modelo mid-session + >300s TTL -> Effort-Lock + alerta TTL
        m = cognitive_hooks.load_metrics("conv_pre")
        m["last_invocation_epoch"] = time.time() - 350.0
        cognitive_hooks.save_metrics(m)

        out_shift = cognitive_hooks.handle_pre_invocation({
            "conversationId": "conv_pre",
            "modelName": "gemini-4-carbon",
            "invocationNum": 3,
            "lastUserInput": "Revisa el módulo",
        })
        msg_shift = out_shift["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("PROTOCOLO GEMINI 4 CARBON", msg_shift)
        self.assertIn("LOCK DE ESFUERZO/MODELO", msg_shift)
        self.assertIn("ALERTA TTL CACHÉ IMPLÍCITA", msg_shift)

        # 4. Modelo Claude tras >=12 turnos -> Extracción literal
        out_claude = cognitive_hooks.handle_pre_invocation({
            "conversationId": "conv_pre",
            "modelName": "claude-sonnet-5-5",
            "invocationNum": 14,
            "lastUserInput": "Continuemos",
        })
        msg_claude = out_claude["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("PROTOCOLO CLAUDE (EXTRACCIÓN LITERAL)", msg_claude)

        # 5. Modelo legacy 3.8 / Argon -> Mantiene marcador PROTOCOLO GEMINI + aviso transición
        out_legacy = cognitive_hooks.handle_pre_invocation({
            "conversationId": "conv_pre",
            "modelName": "gemini-3.8-flash",
            "invocationNum": 15,
            "lastUserInput": "Continuemos",
        })
        msg_legacy = out_legacy["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("PROTOCOLO GEMINI", msg_legacy)
        self.assertIn("TRANSICIÓN 3.8/Argon", msg_legacy)

    def test_hooks_post_invocation_rescues(self):
        """Valida rescates PostInvocation (trailing colon / ask_question y esquema MCP lazy) con tope anti-bucle."""
        # 1. Trailing colon junto a ask_question
        out_colon = cognitive_hooks.handle_post_invocation({
            "conversationId": "conv_post_1",
            "responseText": "Voy a consultar qué prefieres:",
            "toolCalls": [{"name": "ask_question", "args": {}}],
        })
        self.assertEqual(out_colon.get("terminationBehavior"), "force_continue")
        msg = out_colon["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("TRAILING-COLON RESCUE", msg)

        # 2º intento consecutivo se corta para evitar bucle infinito
        out_colon_2 = cognitive_hooks.handle_post_invocation({
            "conversationId": "conv_post_1",
            "responseText": "De nuevo:",
            "toolCalls": [{"name": "ask_question", "args": {}}],
        })
        self.assertEqual(out_colon_2, {})

        # 2. Lazy-MCP nested schema failure registrado en post-tool
        cognitive_hooks.handle_post_tool({
            "conversationId": "conv_post_2",
            "toolCall": {"name": "call_mcp_tool", "args": {"ServerName": "s", "ToolName": "t"}},
            "error": "MCP error -32602: Invalid argument additionalProperties nested object",
        })
        out_mcp = cognitive_hooks.handle_post_invocation({"conversationId": "conv_post_2"})
        self.assertEqual(out_mcp.get("terminationBehavior"), "force_continue")
        msg_mcp = out_mcp["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("LAZY-MCP SCHEMA RESCUE", msg_mcp)

    def test_hooks_pre_tool_circuit_breaker_and_state_guard(self):
        """Valida protección de .zen/state.json y Circuit Breaker tras 2 fallos."""
        # 1. Bloquear edición directa de .zen/state.json
        out_state_deny = cognitive_hooks.handle_pre_tool({
            "conversationId": "conv_guard",
            "toolCall": {"name": "edit_file", "args": {"TargetFile": "/repo/.zen/state.json"}},
        })
        self.assertEqual(out_state_deny.get("decision"), "deny")
        self.assertIn("INTEGRITY GUARD", out_state_deny.get("reason", ""))

        # 2. Permitir otros archivos llamados state.json fuera de .zen/
        out_other_allow = cognitive_hooks.handle_pre_tool({
            "conversationId": "conv_guard",
            "toolCall": {"name": "write_file", "args": {"Path": "/repo/app/state.json"}},
        })
        self.assertEqual(out_other_allow.get("decision"), "allow")

        # 3. Circuit breaker tras 2 fallos
        metrics = cognitive_hooks.load_metrics("conv_guard")
        metrics["consecutive_errors"] = 2
        cognitive_hooks.save_metrics(metrics)

        out_deny = cognitive_hooks.handle_pre_tool({
            "conversationId": "conv_guard",
            "toolCall": {"name": "write_to_file", "args": {"TargetFile": "src/app.py"}},
        })
        self.assertEqual(out_deny.get("decision"), "deny")
        self.assertIn("CIRCUIT BREAKER", out_deny.get("reason", ""))

        out_read = cognitive_hooks.handle_pre_tool({
            "conversationId": "conv_guard",
            "toolCall": {"name": "view_file", "args": {"Path": "src/app.py"}},
        })
        self.assertEqual(out_read.get("decision"), "allow")

    def test_hooks_post_tool_and_stop_gate(self):
        """Valida tracking de write_to_file/TargetFile, view_file y Stop gate con continuationActive."""
        # 1. write_to_file con TargetFile marca code_modified_since_test
        cognitive_hooks.handle_post_tool({
            "conversationId": "conv_stop",
            "toolCall": {"name": "write_to_file", "args": {"TargetFile": "src/main.py"}},
            "error": "",
        })
        # Si continuationActive=True, Stop permite detenerse sin loop
        out_cont = cognitive_hooks.handle_stop_gate({
            "conversationId": "conv_stop",
            "terminationReason": "NO_TOOL_CALL",
            "fullyIdle": True,
            "continuationActive": True,
        })
        self.assertEqual(out_cont.get("decision"), "allow_stop")

        # Con continuationActive=False, Stop exige correr pruebas
        out_stop = cognitive_hooks.handle_stop_gate({
            "conversationId": "conv_stop",
            "terminationReason": "NO_TOOL_CALL",
            "fullyIdle": True,
            "continuationActive": False,
        })
        self.assertEqual(out_stop.get("decision"), "continue")
        self.assertIn("ANTI-CEREMONIALIZATION GATE", out_stop.get("reason", ""))

        # Tras correr test, Stop permite parar
        cognitive_hooks.handle_post_tool({
            "conversationId": "conv_stop",
            "toolCall": {"name": "run_command", "args": {"CommandLine": "node --test"}},
            "error": "",
        })
        out_ok = cognitive_hooks.handle_stop_gate({
            "conversationId": "conv_stop",
            "terminationReason": "NO_TOOL_CALL",
            "fullyIdle": True,
        })
        self.assertEqual(out_ok.get("decision"), "allow_stop")

        # Conteo de view_file hacia sugerencia de eficiencia
        for _ in range(8):
            cognitive_hooks.handle_post_tool({
                "conversationId": "conv_reads_v2",
                "toolCall": {"name": "view_file", "args": {"FilePath": "a.py"}},
                "error": "",
            })
        out_reads = cognitive_hooks.handle_pre_invocation({
            "conversationId": "conv_reads_v2",
            "modelName": "gemini-4-neon",
            "invocationNum": 2,
            "lastUserInput": "Lee el siguiente",
        })
        self.assertIn("SUGERENCIA DE EFICIENCIA", out_reads["injectSteps"][0]["systemMessage"]["systemMessage"])

    def test_project_root_no_readme_false_positive_and_isolation(self):
        """Valida que README.md no secuestre la raíz y el aislamiento entre proyectos."""
        root_repo = Path(self.test_dir) / "monorepo"
        subpkg = root_repo / "packages" / "subpkg"
        subpkg.mkdir(parents=True)
        (root_repo / ".git").mkdir()
        (subpkg / "README.md").write_text("# Subpackage", encoding="utf-8")

        self.assertEqual(zen.find_project_root(subpkg), root_repo.resolve())
        self.assertEqual(cognitive_hooks.find_project_root({"cwd": str(subpkg)}), root_repo.resolve())

    def test_worker_and_transcript_telemetry(self):
        """Valida pizarras satélite zen worker y métricas Gemini 4 en analyze_transcript."""
        class WCreate:
            worker_cmd = "create"
            id = "job_test_01"
            model = "deepseek-flash"
            target = "P03 Statuslines"
            invariants = "Exit 0"

        zen.cmd_worker(WCreate())
        worker_md = self.zen_dir / "workers" / "job_test_01.md"
        self.assertTrue(worker_md.exists())
        self.assertIn("RUNNING", worker_md.read_text(encoding="utf-8"))

        class WComplete:
            worker_cmd = "complete"
            id = "job_test_01"
            evidence = "pytest pass"

        zen.cmd_worker(WComplete())
        self.assertIn("COMPLETED", worker_md.read_text(encoding="utf-8"))

        tpath = Path(self.test_dir) / "sample_transcript.jsonl"
        entries = [
            {"role": "user", "text": "Hola", "model": "gemini-4-hydrogen", "thought_level": "high"},
            {
                "role": "model",
                "model": "gemini-4-hydrogen",
                "functionCall": {"name": "read_file"},
                "thought": "analizando...",
                "usageMetadata": {"promptTokenCount": 1000, "cachedContentTokenCount": 800},
            },
            {
                "role": "model",
                "model": "gemini-4-carbon",
                "thought_level": "low",
                "functionCall": {"name": "edit_file"},
                "usageMetadata": {"promptTokenCount": 1200, "cachedContentTokenCount": 0},
            },
            {"role": "tool", "functionResponse": {"ok": True}},
        ]
        tpath.write_text("\n".join(json.dumps(e) for e in entries), encoding="utf-8")
        stats = zen.analyze_transcript(tpath)
        self.assertEqual(stats["detected_models"], ["gemini-4-hydrogen", "gemini-4-carbon"])
        self.assertGreaterEqual(stats["thought_switch_markers"], 1)
        self.assertEqual(stats["tool_step_zero_thought_rate"], 50.0)
        self.assertEqual(stats["bimodal_zero_cache_misses"], 1)
        self.assertAlmostEqual(stats["cache_hit_ratio"], 36.4, places=1)

    def test_cli_hook_stdio_smoke(self):
        """Valida ejecución real por subprocess stdin/stdout de cognitive_hooks.py."""
        hook_script = Path(__file__).resolve().parent / "cognitive_hooks.py"
        payload = json.dumps({
            "conversationId": "smoke_1",
            "workspacePaths": [self.test_dir],
            "modelName": "gemini-4-neon",
            "invocationNum": 2,
            "lastUserInput": "urgent error sigue roto",
        })
        proc = subprocess.run(
            [sys.executable, str(hook_script), "pre-invocation"],
            input=payload,
            text=True,
            capture_output=True,
            timeout=10,
            check=True,
        )
        parsed = json.loads(proc.stdout.strip())
        self.assertIn("injectSteps", parsed)
        self.assertIn("systemMessage", parsed["injectSteps"][0])

    def test_null_error_and_non_mcp_error_isolation(self):
        """Valida que error=None no incremente fallos ni run_command dispare rescate MCP."""
        cognitive_hooks.handle_post_tool({
            "conversationId": "conv_null_err",
            "toolCall": {"name": "run_command", "args": {"CommandLine": "echo ok"}},
            "error": None,
        })
        m = cognitive_hooks.load_metrics("conv_null_err")
        self.assertEqual(m["consecutive_errors"], 0)

        cognitive_hooks.handle_post_tool({
            "conversationId": "conv_null_err",
            "toolCall": {"name": "run_command", "args": {"CommandLine": "pytest"}},
            "error": "AssertionError: schema validation failed in user unit test",
        })
        out_post = cognitive_hooks.handle_post_invocation({"conversationId": "conv_null_err"})
        self.assertEqual(out_post, {})

    def test_statusline_scripts_with_cost_and_cache(self):
        """Valida ejecución real de zen-statusline.ps1 y zen-statusline.sh con cost y cache."""
        scripts_dir = Path(__file__).resolve().parent
        payload = json.dumps({
            "context_window": {
                "total_input_tokens": 50000,
                "used_percentage": 4.8,
                "current_usage": {"input_tokens": 20000, "cache_read_input_tokens": 80000},
            },
            "model": {"display_name": "Gemini 4 Neon", "effort": "medium"},
            "agent_state": "thinking",
            "cost": {"total_cost_usd": 0.125},
        })

        ps_exe = shutil.which("powershell") or shutil.which("pwsh")
        if ps_exe:
            ps_res = subprocess.run(
                [ps_exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(scripts_dir / "zen-statusline.ps1")],
                input=payload,
                text=True,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(ps_res.returncode, 0, ps_res.stderr)
            self.assertIn("Cache:80%", ps_res.stdout)
            self.assertIn("TRANSICION >=45K", ps_res.stdout)
            self.assertIn("0", ps_res.stdout)
            self.assertRegex(ps_res.stdout, r"\$0[.,]125")

        bash_candidates = [
            r"C:\Program Files\Git\bin\bash.exe",
            shutil.which("bash") or "",
        ]
        bash_exe = next((b for b in bash_candidates if b and Path(b).exists() and "system32" not in b.lower()), None)
        if bash_exe:
            sh_res = subprocess.run(
                [bash_exe, str(scripts_dir / "zen-statusline.sh")],
                input=payload,
                text=True,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(sh_res.returncode, 0, sh_res.stderr)
            self.assertIn("Cache:80%", sh_res.stdout)
            self.assertIn("TRANSICION >=45K", sh_res.stdout)
            self.assertIn("$0.125", sh_res.stdout)


if __name__ == "__main__":
    unittest.main()
