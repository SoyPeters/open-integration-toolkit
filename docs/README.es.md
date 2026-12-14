# Open Integration Toolkit

**Prototipo inicial (v0.3.0)** · [English](../README.md)

Herramientas pequeñas de Python para integraciones confiables. El primer módulo mantiene eventos versionados de consentimiento en SQLite para evitar que reintentos o eventos antiguos sustituyan silenciosamente decisiones más recientes.

## Inicio rápido

Necesitas Python 3.11 o superior. Instala la versión publicada en [PyPI](https://pypi.org/project/open-integration-toolkit/0.3.0/):

```sh
python -m pip install open-integration-toolkit==0.3.0
# Adaptador MCP local opcional:
python -m pip install 'open-integration-toolkit[mcp]==0.3.0'
# Adaptador HTTP opcional:
python -m pip install 'open-integration-toolkit[http]==0.3.0'
```

La versión incluye un [adaptador HTTP](http.md), [recibos y reintentos limitados](receipts.md) y [patrones de integración n8n/Zapier](automation.md), sin afirmar que sean conectores oficiales.

Para desarrollar, clona el repositorio y ejecuta desde su carpeta:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m unittest discover -s tests -v
python examples/consent_demo.py
```

En PowerShell, activa el entorno con `.venv\Scripts\Activate.ps1`.

El ejemplo procesa una retirada de consentimiento con versión 2, luego un permiso antiguo con versión 1 y finalmente un reintento de la retirada. El permiso se mantiene denegado.

## Colaboración

Prueba el [tutorial HTTP con datos sintéticos](tutorial.md#español) y comparte problemas reproducibles en [Issues](https://github.com/SoyPeters/open-integration-toolkit/issues/new/choose) o casos de uso en [Discussions](https://github.com/SoyPeters/open-integration-toolkit/discussions). No compartas datos de clientes ni credenciales.

## Contrato técnico

La aplicación que llama a esta biblioteca debe autenticar cada evento, asignar identificadores únicos globales y usar versiones crecientes de una fuente autorizada por sujeto y ámbito. No uses el orden de llegada como versión. La biblioteca aplica el cambio de estado y registra el evento en una sola transacción. Un estado desconocido se interpreta como denegado. Si falla una consulta, el sistema que envía mensajes debe detener el envío.

## Limitaciones

No es un CRM. El adaptador MCP opcional permite consultar un único sujeto y ámbito configurados por el administrador, en modo de solo lectura y mediante stdio local. Consulta [la configuración MCP](mcp.md). El módulo experimental de webhooks verifica firmas HMAC de un protocolo propio, no de proveedores externos. No envía mensajes, cifra datos ni garantiza cumplimiento normativo. Consulta el [protocolo de webhooks](webhooks.md). Una consulta de consentimiento no es atómica con un envío externo; se necesita coordinación adicional antes de usarlo en producción. SQLite se usa como archivo local. Aún no existen políticas de retención o eliminación de eventos. Utiliza identificadores sintéticos para ejemplos públicos. Incluso los identificadores seudónimos pueden ser datos personales.

El prototipo inicial se desarrolló con asistencia de IA para Christopher Peters. No se han acreditado usuarios externos ni despliegues en producción. Consulta la [hoja de ruta](../ROADMAP.md), las [instrucciones para contribuir](../CONTRIBUTING.md) y la [licencia MIT](../LICENSE).
