---
name: antigravity-zen
description: >-
  Audita y mitiga el estrés cognitivo de la IA, la sobrecarga de memoria de trabajo, los bucles de error y el Context Rot en Google Antigravity v2.0. Provee Pizarra Dinámica (.zen/blackboard.md), consolidación CONCAT, guardas anti-authority-laundering y Lifecycle Hooks deterministas calibrados para Familia Gemini 4 (Hydrogen, Neon, Carbon), Claude 4.6/5.5 y satélites DeepSeek.
---

# ANTIGRAVITY-ZEN v2.0: HIGIENE COGNITIVA Y PIZARRA DINÁMICA

`antigravity-zen` protege la lucidez operativa de agentes en Google Antigravity mediante persistencia fuera de contexto (`.zen/`), calibración de atención práctica (~45K–100K tokens), protección de caché implícita (TTL 300s) y ganchos deterministas (`PreInvocation`, `PostInvocation`, `PreToolUse`, `PostToolUse`, `Stop`).

> **Portabilidad**: Funciona de forma 100% autónoma solo con Python 3 estándar (`scripts/zen.py` + `scripts/cognitive_hooks.py`). La integración con OpenBridge, HarnessBridge y `/swarm` en [`references/multi_model_satellite_architecture.md`](references/multi_model_satellite_architecture.md) es opcional.

---

## 1. CALIBRACIÓN GEMINI 4 Y PRINCIPIOS DE EJECUCIÓN

| Umbral Operativo | Señal de Telemetría | Acción Prescrita |
| :--- | :--- | :--- |
| **Zona Óptima** | `< 45.000` tokens y `CSI < 20` | Trabajo fluido enfocado en 1 tarea atómica. |
| **Alerta de Transición** | `>= 45.000` tokens o `CSI 40-74` | No abrir frentes nuevos; delegar lecturas pesadas (`>3` archivos o logs) a `zen-explorer` / `zen-investigator`; guardar `zen checkpoint`. |
| **Reinicio Obligatorio (CONCAT)** | `>= 100.000` tokens o `CSI >= 75` | Alto el fuego: `zen checkpoint` -> `zen reset-session` -> pedir `/clear`. `SessionStart` recarga `.zen/handoff.md` al ~95% de precisión. |

### Reglas Estructurales v2.0
1. **Effort-Lock & Estabilidad de Caché Implícita (TTL 300s)**:
   - Fija el nivel de razonamiento al inicio del turno y evita mutar de modelo/esfuerzo a mitad de sesión sin `zen checkpoint`.
   - Mantén prefijo estático arriba e inyecta anclas solo en la zona de recencia. Tras `>= 300s` de pausa, revalida el estado con `zen board --show`.
2. **Anti-Authority-Laundering (Separación de Confianza)**:
   - Nunca mezcles órdenes explícitas del usuario (`verified_user_constraints`) con conjeturas de depuración (`active_hypothesis`) ni salidas externas/subagentes (`untrusted_observations`).
   - Prohibido editar `.zen/state.json` directamente; usa exclusivamente `zen.py board` o `zen.py checkpoint`.
3. **Guardas de Herramientas Gemini 4 (`PostInvocation`)**:
   - **Zero-Text `ask_question`**: No emitas prosa introductoria terminada en `:` al invocar `ask_question`.
   - **MCPs Lazy**: Antes de llamar herramientas con objetos anidados (`call_mcp_tool`), lee su esquema JSON exacto (`<appDataDir>/mcp/<server>/<tool>.json`).
4. **Protocolos por Familia de Modelo** (ver detalle completo en [`references/model_playbooks.md`](references/model_playbooks.md)):
   - **Gemini 4 (`hydrogen` / `neon` / `carbon`)**: Preserva `thought_signature`, verifica precondiciones reales y escala la verificación crítica final a `gemini-4-carbon-high` o `zen-auditor` (`/swarm @verifier`).
   - **Legacy (`gemini-3.8-flash`, `gemini-4-argon`)**: Aplica aviso de transición, foco `<45K` y evita reutilizar supuestos de caché antiguos.
   - **Claude `4.6` / `5.5` (Sonnet/Opus)**: Extrae *verbatim* entre comillas las 3–5 líneas conflictivas antes de decidir (*Anti-Sycophancy* / *Anti-Abstention*).

---

## 2. FASE 1: DESESCALADA Y ARQUITECTO AUDITOR (3ª PERSONA)

Antes de editar código o responder ante errores/urgencia:
1. **Mindfulness Analítico**: Los fallos previos son datos telemétricos neutros; descarta urgencia acumulada.
2. **Perspectiva de 3ª Persona**: Evalúa como *"El Arquitecto Auditor"* basándote en archivos leídos y salida real de tests; no concedas premisas erróneas por complacencia.
3. **Detección de Ambigüedad**: Si existe conflicto con contratos previos, pregunta con precisión usando `ask_question` sin prosa previa terminada en `:`.

---

## 3. FASE 2: MOTOR CLI ZEN (CAJA NEGRA ZERO-TOKEN)

Invoca el script portátil directamente desde la raíz del proyecto activo mediante `run_command` (sin desperdiciar tokens leyendo su código):

```bash
# Alias recomendado:
#   python ~/.agents/skills/antigravity-zen/scripts/zen.py [subcomando]
# En Windows PowerShell:
#   python "$HOME/.agents/skills/antigravity-zen/scripts/zen.py" [subcomando]
```

### Pizarra Dinámica (`zen board`)
```bash
# Consultar pizarra y snapshot Git
python ~/.agents/skills/antigravity-zen/scripts/zen.py board --show

# Inicializar objetivo consolidado y foco atómico
python ~/.agents/skills/antigravity-zen/scripts/zen.py board --goal "Objetivo" --target "Micro-tarea activa"

# Separar autoridad: restricción explícita vs hipótesis vs observación no verificada
python ~/.agents/skills/antigravity-zen/scripts/zen.py board --add-constraint "Nunca alterar esquema SQL v1"
python ~/.agents/skills/antigravity-zen/scripts/zen.py board --hypothesis "Timeout causado por pool cerrado"
python ~/.agents/skills/antigravity-zen/scripts/zen.py board --untrusted "Log externo reporta 502 en proxy"

# Tareas, invariantes y dead ends
python ~/.agents/skills/antigravity-zen/scripts/zen.py board --add-task "Módulo A; Módulo B"
python ~/.agents/skills/antigravity-zen/scripts/zen.py board --complete-task "Módulo A" --evidence "pytest -q (exit 0)"
python ~/.agents/skills/antigravity-zen/scripts/zen.py board --add-invariant "100% tipos estrictos"
python ~/.agents/skills/antigravity-zen/scripts/zen.py board --add-dead-end "Regex recursivo: Backtracking O(2^n)"
```

### Auditoría, Checkpoint CONCAT y Memoria Causal
```bash
# Telemetría CSI v2.0, tokens 45K/100K, thought-switch, zero-thought-rate, TTL 300s y cache hit
python ~/.agents/skills/antigravity-zen/scripts/zen.py audit

# Checkpoint CONCAT (incluye git diff --stat y últimos commits automáticamente)
python ~/.agents/skills/antigravity-zen/scripts/zen.py checkpoint --completed "Módulo A" --next-step "Módulo B" --evidence "pytest -q (exit 0)"

# Grafo causal de decisiones y linter IFScale de reglas
python ~/.agents/skills/antigravity-zen/scripts/zen.py memory add --subject "Auth" --predicate "usa" --object "JWT Ed25519" --why "Menor tamaño y verificación determinista"
python ~/.agents/skills/antigravity-zen/scripts/zen.py lint-rules
python ~/.agents/skills/antigravity-zen/scripts/zen.py reset-session
```

### Pizarras Satélite Multi-Modelo (`zen worker`)
```bash
python ~/.agents/skills/antigravity-zen/scripts/zen.py worker create --id "job_01" --model "deepseek-flash" --target "Tests unitarios"
python ~/.agents/skills/antigravity-zen/scripts/zen.py worker complete --id "job_01" --evidence "pytest exit 0"
python ~/.agents/skills/antigravity-zen/scripts/zen.py worker list
```

---

## 4. COMPUERTAS DETERMINISTAS DE CALIDAD

1. **Regla de Oro de los 2 Fallos**: Tras 2 errores consecutivos de herramientas, `PreToolUse` bloquea ediciones a ciegas; consulta `zen board` o delega a `zen-investigator`.
2. **Cero Auto-Certificación**: Ejecuta el comando real de verificación después de la última edición y comprueba salida 0; en tareas críticas o `/swarm`, usa `@verifier` (`zen-auditor` / `gemini-4-carbon-high`).
3. **Concisión Estricta**: Mantén las explicaciones en `< 250` palabras de prosa técnica y evita volcar archivos completos al chat principal.
