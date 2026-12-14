# Módulo AsisYou

`servicio.responder_chat(estudiante, mensaje, sesion, incluir_fuentes=True)` coordina la consulta del estudiante autenticado. Con fuentes activadas entrega `reply` y `fuentes`. La vista de Django es la responsable de obtener el estudiante asociado al usuario de la sesión.

## Responsabilidades

- `conversacion/`: enrutamiento rápido, resolución de entidades, memoria de sesión, aclaraciones y protección de privacidad.
- `ia/`: cliente Ollama, interpretación estructurada, generación académica, extracción de simulaciones y generación documental. Las métricas normales registran tiempos y estados; el modo de depuración puede incluir datos personales y debe estar desactivado fuera de pruebas ficticias.
- `academico/`: consultas académicas, presentación de resultados, detalles de asistencia y contexto de simulaciones. `proveedor_datos.py` concentra la obtención de inscripciones activas, evaluaciones, notas, registros de asistencia y avisos publicados utilizados directamente por el módulo.
- `documental/`: ranking léxico y fragmentación de documentos. `api/rag.py` sigue siendo el adaptador ORM de documentos. `api/management/commands/cargar_reglamentos.py` realiza la ingesta.
- `configuracion.py`: parámetros operativos. Las reglas académicas de cada sección se mantienen en la base de datos.
- `tests/`: pruebas unitarias de lógica, cliente y resultados, usando dobles de prueba cuando corresponde.

## Configuración

Variables opcionales en el entorno del backend:

| Variable | Valor por defecto |
|---|---|
| ASISYOU_LLM_MODEL | qwen3:4b-instruct |
| ASISYOU_OLLAMA_URL | http://127.0.0.1:11434/api/chat |
| ASISYOU_LLM_KEEP_ALIVE | 30m |
| ASISYOU_LLM_TIMEOUT | 150 segundos |
| ASISYOU_LLM_RETRY_TIMEOUT | 90 segundos |
| ASISYOU_RETRY_MAX_FIRST_S | 90 segundos |
| ASISYOU_GENERATION_RETRY | true |
| ASISYOU_DEBUG_LLM | false (solo datos ficticios en local) |
| ASISYOU_GENERATIVE_RESPONSES | true |
| ASISYOU_LOG_METRICS | true |
| ASISYOU_RAG_FRAGMENTOS | 3 (límite 1–10) |
| ASISYOU_INSTITUCION | Universidad Tecnológica del Maule (UTM) |
| ASISYOU_CONTEXTO_SEGUNDOS | 1800 |

Reiniciar el backend después de modificar la configuración. No guardar secretos en Git.

## Integración con otra institución

Adaptar autenticación y permisos (`api/views.py`, `api/auth_views.py`); acceso a datos (`academico/proveedor_datos.py` y modelos); reglas y consultas compartidas (`api/calculos.py`, `api/asistencia_calculos.py`, `api/simulaciones.py`); recuperación de documentos (`api/rag.py` e ingesta); integración del componente React y contrato HTTP. El núcleo conversacional mantiene dependencias con los objetos de inscripción del prototipo: no es un componente universal instalable sin adaptación.

`api/llm.py` conserva las funciones públicas anteriores como fachada de compatibilidad. La versión de cierre conserva las fórmulas y el esquema de PostgreSQL. Incluye avisos en el portal y en el chat; no integra correos, adjuntos ni clasificación automática. El diagnóstico combinado y la predicción de riesgo quedan fuera del alcance.

## Pruebas

Desde `backend`:

```powershell
python manage.py check
python -m unittest discover -s api/asistente -t . -v
```

Las pruebas unitarias no sustituyen la ejecución real de PostgreSQL, Ollama, el navegador y las pruebas de autorización de la API.
