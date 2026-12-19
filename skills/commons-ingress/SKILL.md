---
name: commons-ingress
description: ds-ingress webhooks on Commons. Set up a config event so a sender can start blocks, with the signing secret in vault. Use when setting up, testing or debugging webhook-triggered runs.
---

# ds-ingress

`https://grasp-daas.com/api/ingress[-dev]/v1`. Receives a webhook, verifies it, and publishes a run
request for **every block mapped to the event**.

Use Standard Webhooks. A vendor preset is only for a sender that signs in its own way.

| scheme | Endpoint |
|---|---|
| `standard_webhooks` | `POST /standard-webhooks/{event_id}/` |
| `http_message_signatures` | `POST /http-signatures/{event_id}/` |
| `oauth2` | `POST /oauth/webhook/{event_id}/` (bearer token) |
| `legacy` | `POST /webhook/{event_id}/` |

`{event_id}` is the config event's UUID. It selects the event, and the event selects the tenant, the secret and the blocks.

## Set up

1. Store the signing secret in vault (`commons-vault`). `value` is the base64 of the secret bytes. Keep the returned `key` (`/ds/vault/...`). A `whsec_` secret is stored as the part after the prefix.
2. Create the event:

   ```json
   POST /event/
   {"name": "webshop-orders", "type": "webhook", "status": "active",
    "settings": {"format": "json", "scheme": "standard_webhooks", "validate_payload": false,
                 "keys": [{"vault_ref": "<secret key>"}]}}
   ```

3. Map blocks: `POST /map/workflow-event/` `{"workflow_id", "event_id"}` (or pipeline, clone). The block is `active`.
4. Give the sender `https://grasp-daas.com/api/ingress[-dev]/v1/standard-webhooks/<event_id>/`.
   It signs with `webhook-id`, `webhook-timestamp` and `webhook-signature`.

`legacy` sets `provider` (`xledger`, `hubspot_v1`, `hubspot_v2`, `hubspot_v3`, `tripletex`, `jobbnorge`, `visma_bnxt`, `api_key`) and `vault_ref` to the bare key, and uses `/webhook/<event_id>/`.

## Behaviour

- Workflows and clones receive the body as `payload`.
- A pipeline webhook is a trigger. Its payload is the mapping's settings, and bronze still reads the source.
- The same `webhook-id` is remembered for 10 minutes. A legacy delivery starts a run every time.
- Follow runs in ds-state (`commons-state`).

## Debug

401 = signature or secret mismatch. 404 = unknown event id. 409 = event or mapped block not `active`. 500 = `vault_ref` is not a key of this tenant, or the stored value does not base64-decode.
