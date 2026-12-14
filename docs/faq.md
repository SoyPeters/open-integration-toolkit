# Frequently asked questions / Preguntas frecuentes

## English

**Does the toolkit send messages or manage a CRM?** No. It records versioned consent events and provides narrow integration primitives. Sending, identity management and dispatch coordination are external responsibilities.

**Can I use a provider's webhook signature directly?** No. The toolkit has its own HMAC protocol. Verify the original provider signature separately and map only the necessary data through a trusted bridge.

**What does a duplicate result mean?** An event with the same immutable ID and payload was already recorded. It does not mean its original consent value is still current.

**Why do events need a version?** Delivery order is not authoritative. Each subject/scope needs versions assigned by a trusted source. If you cannot establish an authoritative ordering, do not use this library to infer it.

**Can MCP change permissions?** No. The local adapter is read-only and restricted to a subject and scope configured by an administrator.

**Is this production-ready or compliant with privacy legislation?** No such claim is made. Review authentication, authorization, retention, backups, dispatch timing, deployment security and applicable law independently.

**How can I help?** Submit a reproducible issue or a real use case with synthetic data. Never include credentials, customer records, or raw private payloads. Report vulnerabilities privately using the repository Security tab.

## Español

**¿La herramienta envía mensajes o administra un CRM?** No. Registra eventos de consentimiento versionados. La gestión de identidades, el envío y su coordinación corresponden al sistema externo.

**¿Acepta directamente firmas de otros proveedores?** No. Verifica un protocolo HMAC propio. La firma del proveedor se debe validar por separado mediante un servicio de confianza.

**¿Qué significa un duplicado?** El mismo identificador y contenido ya fueron registrados. No significa que el consentimiento original siga vigente.

**¿Por qué se necesita una versión?** El orden de llegada no determina el orden real. La versión debe provenir de una fuente autorizada para cada sujeto y ámbito.

**¿El adaptador MCP permite cambiar permisos?** No. Es local, de solo lectura y limitado al sujeto y ámbito que configure el administrador.

**¿Está listo para producción o garantiza cumplimiento legal?** No. Cada implementación debe revisar autenticación, autorización, retención, copias de seguridad, coordinación de envíos y normativa aplicable.

**¿Cómo puedo colaborar?** Comparte un caso de uso real o un error reproducible con datos sintéticos. No incluyas credenciales, información de clientes ni cargas privadas. Informa vulnerabilidades por la vía privada del repositorio.
