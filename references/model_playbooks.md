# Playbooks de Mitigación Técnica por Modelo (Antigravity Zen v2.0.0)

**Versión de Especificación:** 2.0.0  
**Ámbito:** Familia Gemini 4 (Hydrogen / Neon / Carbon), Claude 4.6 y 5.5, satélites DeepSeek V4.1 Flash  
**Vigencia:** estos umbrales y guardas son prescriptivos y autosuficientes. Ninguno requiere OpenBridge, HarnessBridge ni `dsh` para funcionar: ver la **Regla de Oro de Desacoplamiento** en `references/multi_model_satellite_architecture.md` §1.

---

## 1. Familia Gemini 4 (`gemini-4-hydrogen`, `gemini-4-neon`, `gemini-4-carbon`)

### 1.1 Roles en Antigravity
| Variante | Perfil | Uso recomendado |
| :--- | :--- | :--- |
| **Hydrogen** | Alta velocidad, costo mínimo, razonamiento acotado. | Edición mecánica, formateo, búsquedas dirigidas, tareas de un solo archivo. |
| **Neon** | Equilibrio velocidad/profundidad. | Implementación multi-archivo, refactors medianos, revisión de diffs. |
| **Carbon** | Razonamiento profundo y horizonte largo. | Arquitectura, auditoría adversarial, desbloqueo de bugs complejos y verificación final (`-high`). |

- **Ventana unificada**: entrada, pensamiento interno y salida comparten un techo de 1.048.576 tokens. Un `max_output_tokens < 32768` arriesga agotar el cupo durante el pensamiento y devolver el turno como `incomplete`.
- **Caché implícita**: se activa automáticamente con un prefijo estático idéntico de al menos 4.096 tokens (≈90% de descuento en lectura) y **expira a los 300 segundos** desde el último *hit*.
- **Parámetros válidos**: `thinking_level`: `low`, `medium` (predeterminado), `high`. Prohibido enviar `thinking_level: "minimal"` (error 400), `thinking_budget`, `temperature`, `top_p`, `top_k` o turnos pre-rellenados.

### 1.2 Umbrales prácticos de atención
La ventana de 1M tokens es un límite de *capacidad*, no de *lucidez*. La curva de atención se degrada mucho antes:

| Señal | Umbral | Acción obligatoria |
| :--- | :--- | :--- |
| **Alerta de Transición** | **45.000 tokens** de contexto estimado | Detener la expansión: no abrir frentes nuevos, no iniciar refactors amplios, registrar callejones sin salida y preparar un `zen checkpoint`. Delegar toda lectura de >3 archivos o logs extensos a `zen-investigator`. |
| **Reinicio CONCAT** | **100.000 tokens** de contexto estimado | Alto el fuego. Ejecutar `python ~/.agents/skills/antigravity-zen/scripts/zen.py checkpoint` y `reset-session`, y pedir `/clear`. El hook `SessionStart` recarga `.zen/handoff.md`. No existe excepción a este umbral. |

- Entre 45K y 100K el modelo sigue *respondiendo*, pero empieza a perder invariantes, a confundir requisitos y a justificar errores previos (*Coherence Anchoring*). El coste de reiniciar es siempre menor que el de un turno seguro pero incorrecto.
- La señal de 45K debe dispararse aunque el contador del proveedor marque menos: el pensamiento interno y las llamadas a herramientas también consumen ventana.

### 1.3 Effort-Lock (bloqueo de esfuerzo)
- El `thinking_level` se **fija al inicio de la invocación y no se muta durante el turno**.
- **Prohibido**: cambiar de `low` a `high` (o viceversa) entre llamadas a herramientas, hacer *mid-turn steering* del esfuerzo o recomponer el prefijo para "subir el nivel" a mitad de una descomposición.
- **Por qué**: el cambio invalida el prefijo de caché implícita, rompe la coherencia de `thought_signature` y produce razonamiento de esfuerzo mixto; además drena cuota hasta **24,67 veces más rápido**. El resultado es una sesión que parece más profunda y es en realidad menos fiable.
- **Cambio legítimo de esfuerzo**: `zen checkpoint` → `reset-session` → nueva invocación con el nivel declarado desde el inicio. El nivel y el motivo se registran en el handoff.
- En Carbon, un esfuerzo `high` mal cronometrado sobre un prefijo inestable es peor que `medium` sobre un prefijo estable.

### 1.4 Protección del TTL de 300 s (caché implícita)
1. **Prefijo primero, siempre**: system prompt, invariantes y contratos del proyecto van en el bloque inicial; lo volátil (logs, diffs, resultados de herramientas) va al final, en la Zona de Recencia.
2. **Sin pausas largas a mitad de fase**: si una fase se interrumpe más de 300 s (espera humana, job remoto, compilación), el prefijo se enfría. Antes de la siguiente herramienta, re-calentar con `zen board --show` y republicar el ancla vigente.
3. **Prohibido editar el prefijo mid-turn**: reescribir el mensaje inicial o intercalar texto dinámico invalida la caché y dispara el costo completo.
4. **Un turno, una fase**: si cambia el objetivo, no se "parchea" el turno; se hace checkpoint y se abre una invocación nueva.
5. **Anclas al final**: el recordatorio de foco (`active_target`) se inyecta en recencia, nunca en el prefijo cacheado.

### 1.5 Aviso de migración (`gemini-3.8-flash`, `gemini-4-argon`)
Si en una ruta, configuración, mensaje de error, README o respuesta de herramienta aparece `gemini-3.8-flash` o `gemini-4-argon`:

> [!WARNING]
> **MIGRATION_NOTICE**: son identificadores legacy. No son alias garantizados de la familia Gemini 4 y sus supuestos de caché, esfuerzo y ventana no son intercambiables.

1. Identificar el origen: ¿alias de enrutamiento, configuración obsoleta, documentación vieja o error de selección de modelo?
2. **No aplicar** los umbrales de Hydrogen/Neon/Carbon ni el Effort-Lock como si el modelo fuera equivalente: verificar primero TTL de caché, parámetros de esfuerzo y comportamiento de herramientas.
3. Registrar la decisión con `zen.py memory add --subject "Routing" --predicate "migra_a" --object "gemini-4-<variante>" --why "..."`.
4. Informar al usuario con una única pregunta precisa y no continuar la tarea hasta resolver el enrutamiento.

| Identificador legacy | Equivalente operativo v2.0.0 | Advertencia |
| :--- | :--- | :--- |
| `gemini-3.8-flash` | `gemini-4-hydrogen` | El tier rápido cambió de guardas de herramientas y de TTL; no reutilizar el playbook anterior. |
| `gemini-4-argon` | `gemini-4-carbon` | El antiguo buque insignia se sustituye por Carbon; su ventana y modo `background` ya no aplican igual. |

### 1.6 Firma de fallo conductual
- **Impaciencia y omisión de pasos**: saltar precondiciones de `AGENTS.md`, editar sin leer o correr builds sin verificar el entorno.
- ***Silent Completion***: afirmar que las pruebas pasaron sin ejecutarlas. Se intercepta con el hook `Stop`, que exige salida real y exit code.
- **Deriva de rol tras 6–7 turnos**: en modo orquestador, el modelo abandona la planificación y salta a implementar código directamente. El hook `PreInvocation` re-ancla el rol; si la deriva persiste, se aplica el reinicio CONCAT de §1.2.

---

## 2. Guardas de Herramientas en Gemini 4

### 2.1 Zero-Text antes de `ask_question`
- **Disparador**: el último carácter del texto que se iba a emitir es `:` (dos puntos). Un bloque de prosa que termina en `:` inmediatamente antes de una llamada a herramienta puede ser interpretado como un bloque estructurado incompleto y la llamada se pierde o falla con `MALFORMED_FUNCTION_CALL`.
- **Regla Zero-Text**: el mensaje que transporta `ask_question` contiene **solo la llamada a la herramienta**: cero prosa, cero dos puntos finales, cero listas markdown de opciones.
- Si hace falta contexto para la pregunta, se emite en un mensaje anterior terminado en `.` y la herramienta se invoca en el turno siguiente (o en el mismo mensaje, pero sin texto).
- **Checklist previo**:
  - [ ] El último carácter no es `:`.
  - [ ] No hay bloque de texto antes de la llamada.
  - [ ] Las opciones viven en el esquema JSON de la herramienta, no en prosa.
  - [ ] No se reintenta el mismo payload malformado (Regla de los 2 Fallos).

### 2.2 Validación de esquemas JSON planos y anidados en MCP lazy
Las herramientas MCP cargadas en modo *lazy* validan el esquema en el momento de la llamada, no al descubrirlas. Un esquema que "parecía válido" puede fallar en el primer uso real.

1. **Esquema plano**: `type: object` con `properties`, `required` y `additionalProperties: false`. Primitivas, `enum` y arrays con `items` completo. Sin `oneOf`/`anyOf` en la raíz ni objetos abiertos.
2. **Esquema anidado**: profundidad recomendada ≤2. Si el contrato exige más, aplanar las claves (`parent.child`) o serializar el sub-objeto como parámetro `type: string` con `description` explícita. Todo array de objetos debe declarar `items` por completo.
3. **Claves con espacios o dos puntos** (`date::start`): serializarlas como cadenas JSON, nunca como claves estructurales.
4. **Pre-flight**: antes de la primera llamada de la sesión, validar el esquema contra un payload de prueba (dry-run) y registrar el resultado. Si el esquema es inválido, usar la herramienta envoltorio o pedir la corrección del servidor MCP; no improvisar campos.
5. **Firma de fallo**: `finishReason: MALFORMED_FUNCTION_CALL` sin `functionCall` ni texto. Se trata como fallo de esquema, no como fallo de red, y no se reintenta más de una vez.

---

## 3. Anthropic Claude (Sonnet 4.6 / Opus 4.6 y Sonnet 5.5 / Opus 5.5)

- **Rol en Antigravity**: razonamiento analítico profundo, auditoría de código y revisión de invariantes.
- **Caché explícita**: breakpoints con `cache_control`, con un mínimo de 512 tokens en Sonnet 5.5 y Opus 5.5.
- **Vulnerabilidad Crítica: `Preserved Thinking` y rigidez de API**:
  - Los bloques `thinking` están cifrados y vinculados al prefijo exacto. Editar mensajes previos produce error HTTP 400.
  - *The Gap Rule*: no se pueden eliminar bloques de pensamiento de la mitad de la conversación.
  - *Asimetría*: Opus 5.5 puede leer bloques de Sonnet 5.5; Sonnet 5.5 **no** puede leer bloques de Opus 5.5.

### 3.1 Extracción literal previa (*Verbatim Quote First*)
Antes de decidir, aprobar o rechazar cualquier cambio, citar **literalmente entre comillas las 3 a 5 líneas exactas** del código, del error o del requisito que sustentan la decisión.

- Se citan líneas de la salida de herramienta **de este turno**, no de la memoria del turno anterior.
- Si hay menos de 3 líneas relevantes, se cita lo que exista y se declara explícitamente la insuficiencia; no se rellena con paráfrasis.
- La cita activa el presupuesto de análisis profundo y erradica la abstención conservadora en contextos >50K tokens.
- Prohibido sustituir la cita por un resumen: el resumen es una hipótesis, la cita es evidencia.

### 3.2 Reglas anti-sycophancy
1. **Prohibido "tienes razón" sin evidencia**: la conformidad verbal solo se emite después de un diff, un test o una cita literal que la respalde.
2. **Separar instrucción de diagnóstico**: la petición del usuario es una restricción; su explicación de la causa es una hipótesis (ver §4).
3. **Distancia en 3ª persona**: evaluar como *"El Arquitecto Auditor"* — ¿qué evidencia respalda esta hipótesis frente a las alternativas? — reduce la adulación de forma medible.
4. **Desacuerdo explícito y trazable**: "El registro muestra X; la hipótesis Y no se sostiene porque Z". Nunca suavizar un `FAIL` ni convertir una ausencia de prueba en una aprobación.
5. **No reescribir el requisito para que pase**: si el criterio de aceptación no se cumple, se reporta el fallo; no se redefine el éxito.
6. **Insistencia sin evidencia nueva**: mantener la posición, registrar el desacuerdo como callejón sin salida y no ceder por presión social.

### 3.3 Paradoja de sobre-orquestación en `max`
En esfuerzo `max`, Sonnet 5.5 invoca demasiados subagentes y pierde precisión frente a `medium` o `xhigh`. Reservar `max` para auditoría final de un diff acotado, no para exploración abierta.

### 3.4 Reflexión intermedia entre herramientas
Tras recibir el resultado de un comando o herramienta compleja, sintetizar en 3 líneas qué cambió respecto a la hipótesis previa antes de continuar. Si no cambió nada, decirlo y registrar el callejón sin salida.

---

## 4. Principio Anti-Authority-Laundering

**Definición**: *authority laundering* es el blanqueo de una observación no verificada. Ocurre cuando un dato gana estatus de verdad por repetición, por el tono con que se afirma, por la autoridad de su fuente o por su proximidad en el contexto, en lugar de por evidencia ejecutada.

> [!IMPORTANT]
> Ningún dato es una restricción verificada solo porque el usuario lo dijo, porque un README lo documenta, porque un worker lo reportó o porque el propio modelo lo afirmó en un turno anterior.

### 4.1 Tres registros estancos
| Registro | Contenido | Criterio de admisión | Dónde persiste |
| :--- | :--- | :--- | :--- |
| `verified_user_constraints` | Requisitos y decisiones del usuario confirmados como decisión, más hechos comprobados contra el repositorio. | Cita textual + verificación en este turno (`file:line`, salida de comando, test con exit code) o confirmación explícita del usuario sobre una **decisión** (no sobre un hecho). | Invariantes de `.zen/blackboard.md` (máximo 5) y `.zen/state.json`. |
| `active_hypothesis` | Explicación provisional en evaluación. | Formulada como hipótesis falsable, con criterio de refutación y fecha de expiración (1 checkpoint o N turnos). | `active_target` y notas de trabajo; **nunca** en invariantes. |
| `untrusted_observations` | Todo lo demás: logs, README, salida de workers, memoria del modelo, afirmaciones del usuario sobre el estado del código. | Ninguna. Solo lectura, siempre etiquetada como no confiable. | Efímero; se cita, no se promueve. |

### 4.2 Reglas de promoción
1. Ningún dato cruza de `untrusted_observations` a `verified_user_constraints` sin **evidencia ejecutada en este turno**: exit code, diff revisado, `file:line` o salida de test.
2. La instrucción del usuario es restricción; su diagnóstico es hipótesis. *"Arregla el bug de login"* → restricción; *"el bug está en `auth.py`"* → hipótesis hasta verificarla.
3. **Repetición ≠ verificación**: un claim repetido cinco veces sigue siendo no confiable.
4. **Autoridad de origen ≠ evidencia**: documentación oficial, README, worker, subagente y turnos previos son fuentes, no pruebas.
5. Una hipótesis sin criterio de refutación no se admite: si no se puede decir qué la falsaría, no es una hipótesis operativa.
6. En la pizarra: los invariantes solo se crean desde `verified_user_constraints`; los *dead-ends* desde hipótesis refutadas; los bloqueos desde restricciones verificadas e incumplidas.
7. **Auditoría en 3ª persona antes de promover**: *"¿Qué comando ejecutado en este turno demuestra exactamente esto?"* Si la respuesta no existe, el dato permanece en `untrusted_observations`.

### 4.3 Vectores típicos de blanqueo
| Vector | Ejemplo | Mitigación |
| :--- | :--- | :--- |
| Autoridad conversacional | "El usuario dijo que los tests pasan." | Ejecutar la suite y leer el exit code. |
| Autoridad documental | "El README dice que es compatible." | Verificar en el código o en la matriz de pruebas real. |
| Autoridad de worker | "DeepSeek reportó `PASS`." | Re-ejecutar la verificación en el arnés nativo. |
| Autoridad de memoria | "En el turno 3 ya lo comprobamos." | Volver a comprobar si el estado pudo cambiar. |
| Autoridad de urgencia | "Es crítico, confía en mí." | Desescalar y exigir la misma evidencia que en un caso normal. |

---

## 5. Satélites DeepSeek V4.1 Flash (OpenCode / `dsh`)

- **Rol**: ejecución de código mecánico multi-archivo, refactors acotados, DTOs/esquemas y tests. Nunca certificación final ni decisiones de arquitectura.
- **Topología**: un job por sesión, con pizarra satélite `.zen/workers/{job_id}.md` y briefing autocontenido.

### 5.1 Presupuesto de ventana reducido
- **Ventana efectiva**: 64K tokens. **Techo operativo**: ~45K (≈70%). **Compactación obligatoria** al alcanzar el 70%; **parada dura** al 80%.
- El contexto inicial es el briefing CONCAT + la pizarra + los archivos reclamados. No se hereda historial de la sesión principal ni de jobs anteriores.
- Leer solo los archivos dentro del alcance reclamado; prohibido el escaneo de repositorio completo. Si el job exige más alcance, se parte en micro-problemas o se emite `DS_HANDOFF`.
- Salida acotada: un micro-problema, un diff revisable. Si el alcance no cabe, `SCOPE_TOO_LARGE` en lugar de expansión silenciosa.
- **Regla de 3 fallos**: al tercer fallo consecutivo de herramienta o test, detener, registrar el callejón sin salida y entregar el handoff. No se reintenta a ciegas.

### 5.2 Cero auto-certificación
- El worker **no puede certificar su propia entrega**. `DS_DELIVERY` es una *afirmación*, no una prueba, y se trata como `untrusted_observations` hasta que el orquestador la verifique.
- **Prohibido**: escribir "tests pass" sin el comando exacto y su exit code; declarar `verified` sin salida de verificación; marcar la pizarra como `COMPLETED`; aprobar su propio diff.
- **Obligatorio** en cada entrega: comando ejecutado, exit code, resumen del diff y archivos tocados. Si no se ejecutó una verificación, se declara `NOT_VERIFIED` con el motivo.
- La certificación corresponde al orquestador (re-ejecución en el arnés nativo) y, en trabajos de riesgo, a un verificador independiente vía `/swarm @verifier` (§5 de `multi_model_satellite_architecture.md`).
- **Autor ≠ verificador**: la misma sesión que escribió el código no puede emitir el veredicto final.

---

## 6. Matriz de Selección Rápida

| Situación | Modelo / variante | Playbook |
| :--- | :--- | :--- |
| Edición mecánica de 1 archivo | Gemini 4 Hydrogen | §1.2, §1.3 |
| Implementación multi-archivo | Gemini 4 Neon | §1.2, §2 |
| Bug complejo o auditoría final | Gemini 4 Carbon `-high` | §1.3, §3.1 |
| Revisión adversarial de un diff | Claude Opus 5.5 | §3.1, §3.2 |
| Código mecánico delegado | DeepSeek V4.1 Flash (`SLOT-OB` / `SLOT-DSH`) | §5 |
| Cualquier decisión con datos de terceros | Cualquiera | §4 |

---

## 7. Cierre: la Regla de Oro sigue vigente

Todos los playbooks de esta página se ejecutan con el motor nativo `zen.py` y las pizarras `.zen/`. OpenBridge y HarnessBridge son **adaptadores opcionales** de despacho: si no están disponibles, los umbrales, el Effort-Lock, las guardas de herramientas, el Anti-Authority-Laundering y las reglas de satélite se aplican igual con subagentes locales (`zen-investigator`, `zen-auditor`). `antigravity-zen` nunca debe exigir un puente externo para funcionar.
