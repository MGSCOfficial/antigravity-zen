# ARQUITECTURA SATÉLITE MULTI-MODELO PARA ANTIGRAVITY-ZEN (PIZARRAS FEDERADAS)

**Versión de Especificación:** 2.0.0  
**Fecha:** 2026-11-08 · Revisión 2.0.0  
**Autor:** `AGENT-SYSTEM-ARCHITECT`  
**Compatibilidad:** Antigravity Zen v2.0.0 Standalone + ecosistema AntigravityBridge (OpenBridge + HarnessBridge)

---

## 1. El Principio de Invarianza: Independencia Absoluta de Zen

Antigravity Zen fue diseñada como una suite de higiene cognitiva universal sustentada en la literatura de atención de Transformers y Carga Cognitiva (Levy et al., Laban et al.).

> [!IMPORTANT]
> **Regla de Oro de Desacoplamiento**:  
> `antigravity-zen` **NUNCA** debe depender de OpenBridge, HarnessBridge, OpenCode, `dsh` ni ningún proveedor externo. Si un usuario descarga o clona la carpeta `antigravity-zen`, debe funcionar de forma autónoma, limpia y completa en cualquier proyecto utilizando únicamente su motor CLI nativo (`zen.py`) y sus pizarras en `.zen/`.

La integración con AntigravityBridge descrita en este documento es una **capa de adaptación opcional**: añade despacho remoto, bloqueos distribuidos y verificación cruzada, pero cada mecanismo conserva una degradación local equivalente (§7). Ninguna instrucción de esta arquitectura puede convertir un puente en requisito obligatorio.

---

## 2. El Desafío del Multi-Modelo: Por qué una sola pizarra colapsa

En una sesión mono-modelo (Gemini 4 Hydrogen/Neon o Claude 5.5):
* Una única Pizarra Dinámica (`.zen/blackboard.md`) almacena:
  - Objetivo consolidado
  - Foco atómico inmediato (`active_target`)
  - Tareas pendientes y completadas con evidencia
  - Invariantes técnicas (máximo 5)
  - Callejones sin salida (*dead-ends*) descartados

Si 3 modelos externos (ej. DeepSeek V4.1 Flash en scaffolding, Nemotron en tests y Gemma en validación) intentan leer y escribir en esa misma pizarra:
1. **Colisión de Foco (*Target Clash*)**: El campo `active_target` cambiaría erráticamente entre lo que hace el worker A y el worker B.
2. **Contaminación de Contexto (*Context Pollution*)**: Los logs de error temporales de un worker invadirían la memoria del agente principal, elevando artificialmente el índice de estrés cognitivo (CSI).
3. **Desalineación de Directivas**: Modelos de diferente tamaño de ventana interpretarían los invariantes globales de formas divergentes.
4. **Colisión de Archivos (*Write Clash*)**: Dos workers con ventanas y modelos distintos editando el mismo archivo producen un diff imposible de atribuir y una regresión que ningún test aislado detecta.

Los puntos 1–3 se resuelven con pizarras federadas; el punto 4 exige bloqueos de archivo explícitos (§4.1).

---

## 3. La Solución: Pizarras Federadas (Maestra y Satélites)

Para preservar la lucidez de la IA principal sin sobrecargar el sistema, se implementa el modelo de **Pizarras Satélite**:

```
                         ┌────────────────────────────────────────┐
                         │      PIZARRA MAESTRA (Project Root)    │
                         │          .zen/blackboard.md            │
                         │   (Gobernada por Gemini 4 / Claude)    │
                         └───────────────────┬────────────────────┘
                                             │
                       ┌─────────────────────┴─────────────────────┐
                       │                                           │
          (Despacho Worker A)                         (Despacho Worker B)
                       │                                           │
         ┌─────────────▼───────────────┐             ┌─────────────▼───────────────┐
         │     PIZARRA SATÉLITE A      │             │     PIZARRA SATÉLITE B      │
         │ .zen/workers/P01_auth.md    │             │ .zen/workers/P02_dtos.md    │
         │ (DeepSeek V4.1 - SLOT-OB)   │             │ (DeepSeek V4.1 - SLOT-DSH)  │
         └─────────────┬───────────────┘             └─────────────┬───────────────┘
                       │                                           │
                       └─────────────────────┬─────────────────────┘
                                             │ (Consolidación CONCAT al concluir)
                                             ▼
                         ┌────────────────────────────────────────┐
                         │   Actualización de Tarea Verificada    │
                         │   en Pizarra Maestra (.zen/state.json) │
                         └────────────────────────────────────────┘
```

**Límite estructural**: la pizarra maestra la escribe únicamente el agente principal. Los workers solo escriben su satélite y su diff; la consolidación es unilateral y verificada.

### 3.1 Estructura de una Pizarra Satélite (`.zen/workers/{job_id}.md`)
Una sub-pizarra satélite es ultra-compacta (<100 tokens de directivas) y solo contiene:
```markdown
# WORKER BOARD: [job_id]
* **Modelo Asignado:** opencode/deepseek-v4.1-flash
* **Micro-Problema:** P01 - Generación de Tests de Autenticación
* **Entorno Aislado:** .scratch/sandbox_job_01/
* **Slot:** SLOT-OB | SLOT-DSH | LOCAL
* **Archivos Reclamados:** src/auth/session.py, tests/test_auth.py (bridge_claim_files)
* **Invariantes del Worker:** 100% PASS en 'python -m pytest', cero dependencias no autorizadas.
* **Presupuesto de Ventana:** 64K efectivos; compactar al 70% (~45K).
* **Estado:** RUNNING | COMPLETED | BLOCKED
```

### 3.2 Creación portable de la pizarra satélite
```bash
# macOS / Linux (bash):
python ~/.agents/skills/antigravity-zen/scripts/zen.py worker create \
  --id "P01_auth" \
  --model "deepseek-v4.1-flash" \
  --target "P01 - Tests de autenticación" \
  --invariants "pytest 100% PASS; sin dependencias nuevas"

# Windows (PowerShell):
python "$HOME/.agents/skills/antigravity-zen/scripts/zen.py" worker create `
  --id "P01_auth" `
  --model "deepseek-v4.1-flash" `
  --target "P01 - Tests de autenticación" `
  --invariants "pytest 100% PASS; sin dependencias nuevas"
```
Si `python` no está en el `PATH`, usar `python3` (POSIX) o `py -3` (Windows). El motor es solo biblioteca estándar: no requiere entorno virtual ni paquetes externos.

### 3.3 Protocolo de Consolidación (Zero-Leakage)
1. El Agente Principal adquiere un slot global (§4.2) y reclama los archivos con `bridge_claim_files` (§4.1). Sin slot no hay despacho remoto.
2. Se genera la sub-pizarra efímera en `.zen/workers/{job_id}.md` con el slot y los archivos reclamados.
3. El worker en OpenCode o `dsh` trabaja en su sandbox aislado, con un único job y su presupuesto de ventana reducido.
4. El worker **no certifica** su entrega: reporta comando, exit code, diff y `NOT_VERIFIED` cuando corresponda (`model_playbooks.md` §5.2).
5. Al completarse, el mediador libera *claims* y slot, extrae el entregable y el diff, y **re-ejecuta** la verificación en el arnés nativo:
   ```bash
   python ~/.agents/skills/antigravity-zen/scripts/zen.py board --complete-task "P01" --evidence "Worker DeepSeek V4.1: pytest 24 passed (exit 0)"
   python ~/.agents/skills/antigravity-zen/scripts/zen.py worker complete --id "P01_auth" --evidence "pytest 24 passed (exit 0)"
   ```
6. Si el trabajo es de riesgo, el veredicto final se escala a `/swarm @verifier` (§5).
7. Se elimina o archiva `.zen/workers/{job_id}.md`.
8. La Pizarra Maestra de Antigravity permanece limpia, pura y sin residuos de atención.

---

## 4. Integración Moderna con el Ecosistema AntigravityBridge

AntigravityBridge es la capa que conecta Antigravity con workers remotos. En v2.0.0 se integran dos mecanismos de coordinación —**bloqueos de archivo y cupo de slots**— más un patrón de auditoría final (§5). Todos son opcionales y tienen sustituto local.

### 4.1 Bloqueos de archivo con `bridge_claim_files`
Antes de que un worker escriba, el mediador reclama las rutas exactas que va a tocar:

```text
bridge_claim_files(
  job_id   = "P01_auth",
  paths    = ["src/auth/session.py", "tests/test_auth.py"],
  mode     = "write",          # write = exclusivo; read = compartido
  ttl_s    = 1800              # expiración del claim
)
```

Reglas de operación:
1. **Reclamar antes de escribir, siempre**. Un worker no puede editar una ruta que no aparece en su claim.
2. **Rutas normalizadas y exactas**: sin globs ambiguos, sin rutas relativas a directorios distintos, sin rutas absolutas de una máquina concreta. Para archivos nuevos se reclama el directorio padre.
3. **Modo `write` exclusivo**: dos jobs no pueden mantener un claim `write` sobre la misma ruta. Los claims `read` son compartidos, pero no permiten editar ni ejecutar tests que muten el archivo.
4. **Renovación y liberación**: el claim se renueva mientras el job vive y se libera en un bloque `finally` (éxito, fallo o timeout). Un job caído no puede retener el claim más allá de `ttl_s`.
5. **Claim huérfano**: solo se recupera tras expirar el TTL y con arbitraje explícito. Nunca se roba un claim activo "porque parece trabado".
6. **Conflicto**: se resuelve con el **Arbitraje en 3 Vías** de `agentic-team-orchestrator`:
   - *Delegación*: el cambio se encarga al job que ya posee el claim.
   - *Cola de Espera*: se encola hasta la liberación.
   - *Worktree Aislado*: `git worktree` para trabajar sin colisión y consolidar después.

### 4.2 Cap global de 2 slots (`SLOT-OB` y `SLOT-DSH`)
El sistema no admite más de **dos jobs remotos concurrentes** en total, uno por puente:

| Slot | Puente | Herramientas típicas | Capacidad | Notas |
| :--- | :--- | :--- | :--- | :--- |
| **`SLOT-OB`** | OpenBridge | `openbridge_start_task`, `openbridge_check_task` | 1 job | Prioridad para código mecánico multi-archivo; requiere claim de archivos. |
| **`SLOT-DSH`** | HarnessBridge (`dsh`) | `harness_start_task`, `harness_list_active_tasks` | 1 job | Prioridad para jobs de investigación/refactor con sandbox nativo; mismo claim obligatorio. |

Reglas:
1. **Cupo duro = 2**. Un tercer job remoto no acelera nada: multiplica colisiones de archivos y compite por la misma cuota de atención del arquitecto. Se encola o se ejecuta localmente.
2. **Orden de adquisición**: `SLOT-OB` primero; `SLOT-DSH` como segundo carril o alternativa si OpenBridge no está configurado. Con ambos ocupados, solo se admite trabajo **local** (subagentes read-only o el chat principal).
3. **El slot se libera** al completar, al fallar o al expirar su TTL. Un job colgado no bloquea el cupo indefinidamente.
4. **Un job por slot**: prohibido multiplexar dos micro-problemas en el mismo slot.
5. **Los subagentes locales y el chat principal no consumen slots**: `zen-investigator` y `zen-auditor` operan siempre, incluso con ambos slots ocupados. Esta es la degradación standalone de §6.2.
6. **Registro**: el slot y el claim se anotan en la pizarra satélite y en `.zen/workers/workers_index.json`; al consolidar se verifica que ambos quedaron liberados.

### 4.3 Interacción entre claims y slots
- El slot se adquiere **antes** del claim; el claim se libera **antes** que el slot.
- Si un job no puede obtener el claim de una ruta, no ocupa el slot esperando: se encola el micro-problema y se libera el slot.
- Un claim sin slot activo es un claim huérfano y se audita en la consolidación.

---

## 5. Patrón `/swarm @verifier`: Auditoría Final Independiente

La entrega de un worker es una afirmación; el veredicto final requiere un tercero. El patrón `/swarm @verifier` escala la auditoría a un contexto limpio y sin sesgo de autor.

### 5.1 Cuándo se invoca
- Antes de un merge o commit a la rama principal.
- Diff de alto riesgo (autenticación, migraciones, pagos, permisos, serialización).
- Toda entrega de un worker remoto.
- Tras 2 fallos consecutivos del mismo worker o del mismo enfoque.
- Cuando el autor y el revisor serían la misma sesión.

### 5.2 Destino de la escalada
| Destino | Cuándo | Ventaja |
| :--- | :--- | :--- |
| **`gemini-4-carbon-high`** | Auditoría cruzada de alto riesgo, diff grande o decisión arquitectónica. | Contexto limpio, razonamiento profundo, mirada de otro proveedor de atención. |
| **`zen-auditor`** | Verificación local, sin puentes, o cuando los slots están ocupados. | Subagente nativo read-only; disponible siempre. |

Ambos destinos son intercambiables en contrato; la elección es operativa, no estructural.

### 5.3 Contrato del verificador
1. **Read-only**: no edita código, no reescribe tests, no firmas `COMPLETED`.
2. **Clean-room**: recibe el diff, los criterios de aceptación, las rutas reclamadas y los claims del worker; **no** recibe el razonamiento del autor ni su historial de intentos.
3. **Adversario**: su trabajo es refutar, no confirmar. Debe intentar reproducir el fallo y verificar la evidencia declarada.
4. **Salida obligatoria**:
   ```text
   VERDICT: PASS | FAIL | INCONCLUSIVE
   EVIDENCE: <comando + exit code + file:line>
   UNVERIFIED: <lista de afirmaciones sin prueba>
   BLOCKING: <hallazgos que impiden el merge>
   ```
5. **Prohibido aprobar su propio trabajo**: si el verificador participó en la implementación, se sustituye por otro destino.
6. **Ciclo máximo 2**: un `FAIL` vuelve al worker con el hallazgo registrado como *dead-end*; tras dos ciclos sin `PASS`, decide un humano. No se entra en bucle de reintentos.
7. **`INCONCLUSIVE` no es `PASS`**: si no se puede verificar, se reporta como tal y se bloquea el merge.

### 5.4 Flujo
```text
worker entrega (DS_DELIVERY)
        │
        ▼
orquestador re-ejecuta tests ──► ¿falla? ──► devolver al worker (1 ciclo)
        │
        ▼
/swarm @verifier ──► gemini-4-carbon-high | zen-auditor
        │
        ├── PASS ──► consolidar en pizarra maestra + commit
        ├── FAIL ──► dead-end + devolver al worker (máx. 2 ciclos)
        └── INCONCLUSIVE ──► bloquear y elevar a humano
```

### 5.5 Fallback standalone
Sin AntigravityBridge, `/swarm @verifier` se ejecuta igualmente con `zen-auditor` como destino único. El patrón no depende de un puente: depende de que **autor ≠ verificador** y de que el veredicto incluya evidencia.

---

## 6. Portabilidad y Desacoplamiento

### 6.1 Rutas portables
Toda ruta de esta arquitectura es relativa al home del usuario:

```bash
python ~/.agents/skills/antigravity-zen/scripts/zen.py [comando]
```

- **Windows (PowerShell)**: `python "$HOME/.agents/skills/antigravity-zen/scripts/zen.py" [comando]`
- **Windows (CMD)**: `python "%USERPROFILE%\.agents\skills\antigravity-zen\scripts\zen.py" [comando]`
- **POSIX**: `python3 ~/.agents/skills/antigravity-zen/scripts/zen.py [comando]`

Prohibido hardcodear rutas absolutas de una máquina concreta (perfiles de usuario, letras de unidad o `/home/<usuario>/`) en pizarras, plantillas o documentación.

### 6.2 Degradación sin puentes
| Capacidad v2.0.0 | Con AntigravityBridge | Sin AntigravityBridge (standalone) |
| :--- | :--- | :--- |
| Pizarras satélite | `.zen/workers/{job_id}.md` + índice | Idéntico: `zen.py worker create/complete/list` |
| Bloqueo de archivos | `bridge_claim_files` | Claim manual en la pizarra + `Engineering/CONCURRENCY_BOARD.md` |
| Concurrencia remota | `SLOT-OB` + `SLOT-DSH` (máx. 2) | Un worker local a la vez; subagentes read-only en paralelo |
| Verificación final | `gemini-4-carbon-high` o `zen-auditor` | `zen-auditor` |
| Consolidación | `zen.py board --complete-task` + evidencia | Idéntico |
| Memoria causal | `zen.py memory add/query` | Idéntico |

### 6.3 Regla de Oro, verificada
Antes de añadir cualquier instrucción a este documento, aplicar la prueba de desacoplamiento: *¿sigue funcionando `antigravity-zen` si se elimina OpenBridge, HarnessBridge, `dsh` y la red?* Si la respuesta es no, la instrucción pertenece a un adaptador opcional, no al núcleo de Zen.

---

## 7. Checklist de Concurrencia (Turno Cero)

- [ ] ¿El slot está libre y registrado (`SLOT-OB` / `SLOT-DSH`)? ¿Se respeta el cap de 2?
- [ ] ¿Cada ruta a escribir está reclamada con `bridge_claim_files` (o claim manual en standalone)?
- [ ] ¿La pizarra satélite declara modelo, micro-problema, slot, archivos e invariantes?
- [ ] ¿El worker tiene presupuesto de ventana declarado y prohibición de auto-certificarse?
- [ ] ¿El verificador es distinto del autor y recibió un contexto limpio?
- [ ] ¿Claims y slot quedaron liberados tras la consolidación?
- [ ] ¿La pizarra maestra quedó sin residuos y con evidencia verificada?
