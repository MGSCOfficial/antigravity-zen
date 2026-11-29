# Antigravity Zen v2.0

> **Dynamic Blackboard, Cognitive Hygiene Engine & Deterministic Lifecycle Hooks for Google Antigravity**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Version-2.0.0-emerald.svg)](#)
[![Compatibility](https://img.shields.io/badge/Antigravity-2.0+-indigo.svg)](#)

**Antigravity Zen** mitiga la degradación de contexto (*Context Rot*), los bucles de error, la rotura de caché implícita (TTL de 300 s) y el lavado de autoridad en **Google Antigravity** para la familia **Gemini 4** (`Hydrogen`, `Neon`, `Carbon`), **Claude 4.6 / 5.5** y satélites **DeepSeek V4.1 Flash**.

Combina una **Pizarra Dinámica fuera de contexto** (`.zen/blackboard.md`), compactación mecánica Git (`.zen/handoff.md`), telemetría de sesión (`zen.py audit`) y un gobernador completo de 6 eventos en `cognitive_hooks.py`.

---

## Novedades Clave en v2.0.0

1. **Calibración Gemini 4 (`45K / 100K`) + TTL Cache Cliff (`300s`)**:
   - Alerta temprana a los `45.000` tokens y reinicio CONCAT obligatorio a los `100.000` tokens en `zen.py`, `cognitive_hooks.py` y los statuslines `.ps1`/`.sh`.
   - Cuenta regresiva del TTL de 300 s de la caché implícita y bloqueo de coherencia *Effort-Lock* ante cambios de modelo a mitad de sesión.
2. **Gobernador de Ciclo de Vida Ampliado (`PostInvocation` + `systemMessage`)**:
   - Migra el formato obsoleto `ephemeralMessage` al estándar oficial `injectSteps[].systemMessage`.
   - Incorpora `PostInvocation` con `"terminationBehavior": "force_continue"` para rescatar texto terminado en `:` junto a `ask_question` y errores de esquema JSON en MCPs *lazy*.
3. **Defensa Anti-Authority-Laundering**:
   - Separa explícitamente en `.zen/state.json` las restricciones verificadas del usuario (`verified_user_constraints`), hipótesis activas (`active_hypothesis`) y observaciones externas (`untrusted_observations`).
   - `PreToolUse` bloquea ediciones directas manuales sobre `.zen/state.json` y `.zen/runtime_metrics.json`.
4. **Compactación Mecánica Git y Telemetría Avanzada**:
   - `render_blackboard()` y `render_handoff()` extraen `git status --short`, `git diff --stat` y `git log -n 3` de forma determinista.
   - `zen.py audit` reporta modelos detectados, `thought_switch_markers`, `tool_step_zero_thought_rate`, `bimodal_zero_cache_misses` y `cache_hit_ratio`.

---

## Motor CLI Real (`scripts/zen.py`)

Requiere únicamente Python 3.9+ sin dependencias externas:

```bash
# Audita el transcript activo, CSI v2.0 (0-100), entropía Shannon y métricas Gemini 4
python scripts/zen.py audit

# Gestiona la Pizarra Dinámica (.zen/blackboard.md y .zen/handoff.md)
python scripts/zen.py board --show
python scripts/zen.py board --goal "Objetivo consolidado" --target "Siguiente paso atómico"
python scripts/zen.py board --add-constraint "Restricción explícita del usuario"
python scripts/zen.py board --hypothesis "Hipótesis de depuración (no confirmada)"
python scripts/zen.py board --untrusted "Salida externa sin verificar"
python scripts/zen.py board --add-task "Tarea A; Tarea B"
python scripts/zen.py board --complete-task "Tarea A" --evidence "python scripts/test_zen.py (exit 0)"
python scripts/zen.py board --add-dead-end "Enfoque X: Motivo del fallo"

# Guarda un checkpoint CONCAT consolidado y restablece el contador de errores
python scripts/zen.py checkpoint --completed "Tarea A" --next-step "Tarea B" --evidence "pytest -q"

# Grafo causal de decisiones y auditoría de reglas (IFScale)
python scripts/zen.py memory add --subject "Cache" --predicate "usa" --object "TTL 300s" --why "Protección de prefijo"
python scripts/zen.py memory query --term "Cache"
python scripts/zen.py lint-rules

# Prepara .zen/handoff.md para reiniciar la sesión con /clear
python scripts/zen.py reset-session

# Pizarras satélite aisladas para workers externos
python scripts/zen.py worker create --id "job_01" --model "deepseek-flash" --target "Tests P01"
python scripts/zen.py worker complete --id "job_01" --evidence "exit 0"
python scripts/zen.py worker list
```

---

## Estructura del Repositorio

```text
antigravity-zen/
├── SKILL.md                          # Protocolo operativo principal v2.0
├── plugin.json                       # Manifiesto de plugin (v2.0.0, MIT)
├── hooks.json                        # Configuración portable de 6 Lifecycle Hooks
├── LICENSE                           # Licencia MIT
├── scripts/
│   ├── zen.py                        # Motor CLI de pizarra, auditoría y CONCAT
│   ├── cognitive_hooks.py            # Hooks: SessionStart, PreInvocation, PostInvocation, PreToolUse, PostToolUse, Stop
│   ├── test_zen.py                   # Suite de pruebas unitarias e integración
│   ├── zen-statusline.ps1            # Statusline Windows PowerShell (45K/100K, Cache%, TTL)
│   └── zen-statusline.sh             # Statusline Bash/POSIX (45K/100K, Cache%, TTL)
├── templates/
│   ├── blackboard_template.md        # Plantilla de pizarra dinámica v2.0
│   └── handoff_template.md           # Plantilla de handoff CONCAT
└── references/
    ├── model_playbooks.md            # Playbooks Gemini 4, Claude 4.6/5.5 y DeepSeek V4.1
    └── multi_model_satellite_architecture.md  # Pizarras federadas, Bridge y /swarm @verifier
```

---

## Instalación y Uso

1. **Como Skill Global**: Clona o copia este repositorio en `~/.agents/skills/antigravity-zen/` (en Windows: `C:\Users\<USUARIO>\.agents\skills\antigravity-zen\`).
2. **Lifecycle Hooks**: Incluye `hooks.json` en tu configuración global de hooks (`~/.gemini/config/hooks.json`, apuntando la ruta a `scripts/cognitive_hooks.py`) o a nivel de proyecto. Eventos activos: `SessionStart`, `PreInvocation`, `PostInvocation`, `PreToolUse`, `PostToolUse` y `Stop`.
3. **Pruebas Automatizadas**:
   ```bash
   python scripts/test_zen.py
   ```

---

## Autor y Licencia

- **Desarrollo y Arquitectura**: **MGSC** ([@MGSCOfficial](https://github.com/MGSCOfficial))
- **Licencia**: Código abierto bajo licencia [MIT](LICENSE).
