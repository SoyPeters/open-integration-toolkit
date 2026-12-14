# Automation integration patterns (n8n / Zapier)

These are architecture examples, not published marketplace connectors or verified integrations with either SaaS platform.

For a webhook-based workflow, choose an authoritative upstream source that assigns a globally unique immutable event ID and a monotonic version for each subject/scope. If the platform cannot supply authoritative versions, solve ordering upstream before using the toolkit.

1. Receive and verify the source provider's own webhook using its documented signature scheme.
2. Map only the necessary fields into a consent event: event_id, subject (opaque identifier), scope, version, granted (boolean).
3. Send the canonical event through a trusted signing bridge that controls the toolkit's secret. Sign the exact transmitted UTF-8 bytes and send them to the endpoint described in [HTTP integration](http.md). Do not expose the signing key in task histories, workflow definitions, logs, or shared screenshots.
4. Treat a 200 response as acknowledgement of the event's recorded outcome, not as authorization to send a message.
5. Route temporary 503 responses to bounded retry or a dead-letter queue while retaining the same event ID and payload. Send 409 conflicts for human investigation.

For n8n: a source trigger or Webhook node can feed a mapping step, followed by an HTTP Request node to a trusted internal signing bridge, then a conditional branch for outcomes. Configure workflow execution retention to minimize sensitive data and use credentials managed by the deployment. The bridge, not a generic n8n node, generates the toolkit signature.

For Zapier: a trigger and mapping step can forward the normalized event to an authenticated signing bridge using an approved connected action. Avoid raw secret material in Code steps or task data. Configure retry handling according to the plan and available actions; do not assume every Zap supports the same retry features.

The bridge is deployment-specific and is not provided by the localhost demo. The demo shows the receiver and the signing operation separately for synthetic events. Never forward CRM exports or client identifiers to a public demo. Neither architecture solves the gap between checking consent and dispatching a message; a separate coordination mechanism is needed.

## Español

Estos son patrones de arquitectura, no conectores oficiales. La versión debe venir de una fuente autorizada; un reintento conserva el mismo ID, versión y contenido. Usa un servicio de firma de confianza con sus secretos fuera del historial de automatización. Un resultado 200 confirma el registro, no autoriza un envío. Los conflictos se investigan, y los fallos temporales se reintentan de forma limitada. Los ejemplos no han sido ejecutados en cuentas reales de n8n ni Zapier.
