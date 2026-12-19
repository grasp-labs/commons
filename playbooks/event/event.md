---
name: event
slug: event
domain: event
description: "Set up a webhook event: store the signing secret in ds-vault, point the ds-config event at that key, and give the sender the ds-ingress URL that contains the event id."
when_to_use: "Use when an external system must start a workflow, clone or pipeline by POST, or when that call returns 400, 401, 404, 409, 422, 500 or 503."
prefer_skills: []
related_tools: [write, cat, ls, schema, rm, status]
examples: [playbook/event/examples/event.json]
---
An event is one webhook. ds-config stores the event, ds-vault stores the signing secret, and ds-ingress checks the POST and starts every block mapped to the event. Use Standard Webhooks. A vendor preset is for a sender that signs in its own way.

## Set it up

1. Store the signing secret. `write /vault` with `status: active` and `value` set to the base64 of the secret bytes. The response `key` is `/ds/vault/<store>/<tenant_id>/<secret_id>/<dev|prod>`. Config uses that key. A secret given as `whsec_<base64>` is stored as the part after `whsec_` (`playbook/event/examples/event.json`).
2. `schema /config/events`, then `write /config/events` with `type: webhook`, `status: active`, and

```json
{"format": "json", "scheme": "standard_webhooks", "validate_payload": false,
 "keys": [{"vault_ref": "<key from step 1>"}]}
```

`format` is `json`. `keys` holds one key, or two while you rotate. The returned `id` is the event id.

3. Map it. The block is `active` and has a `topic_id`: `/config/maps/workflow-events` `{event_id, workflow_id}`, `/config/maps/clone-events` `{event_id, clone_id}`, or `/config/maps/pipeline-events` `{event_id, pipeline_id, settings}` with `settings.strategy_policy` (`pipeline-triggers`).
4. Give the sender the URL. `status` on `/state/jobs` shows the run.

## The secret

ds-config stores the key and checks it is a ds-vault key of your tenant. ds-vault stores the secret; a read returns the key, never the value. On each POST, ds-ingress loads the event named by the URL, fetches that key, base64-decodes the stored value, and checks the signature. A second key applies on the next delivery. A new `value` on the same secret keeps the key; ds-ingress can keep the previous bytes for 5 minutes.

An Ed25519 sender (`v1a`) sets `keys[].public_key` to the base64 public key (optional `whpk_` prefix) and leaves `vault_ref` empty. `key_id` and `alg` stay empty here.

## The URL

`POST https://grasp-daas.com/api/ingress/v1/standard-webhooks/<event_id>/`

Development is `/api/ingress-dev/v1/`. `/api/ingress/v1` is ds-ingress. `standard-webhooks` is the scheme: headers `webhook-id`, `webhook-timestamp`, `webhook-signature` (`v1`). `<event_id>` is the UUID from step 2. It selects the event, which selects the tenant, the secret and the blocks. Another id is another event, or 404. A standard event sent to `/webhook/` is 400 `event is not configured for this route`.

The body is non-empty JSON. A workflow or clone receives it as `payload`. At 800 KiB or more, or when the event does not fit a Kafka message, it is stored and the run receives `payload_uri`. A pipeline's payload is the mapping's `settings`; bronze reads the source. The same `webhook-id` is remembered for 10 minutes and a repeat returns 200. A new id starts a run.

`validate_payload: true` checks the body against `schema_id` (422 on mismatch, 500 when the schema is missing).

## Other schemes

| scheme | Path after `/v1/` | Authentication |
| --- | --- | --- |
| `http_message_signatures` | `http-signatures/<event_id>/` | RFC 9421. Unique `key_id` per key. `hmac-sha256` uses `vault_ref`; `ed25519` uses `public_key`. Covers `@method`, `@target-uri`, `content-digest`; `created` within 5 minutes. |
| `oauth2` | `oauth/webhook/<event_id>/` | Platform bearer token of the event's tenant. Grants `ingress:createIngest` and `config:getEvent`. |
| `legacy` | `webhook/<event_id>/` | `provider` and bare `settings.vault_ref`. |

Unset `scheme` means `legacy`. `provider: oauth` with no scheme means `oauth2`.

`legacy` providers, and the header the sender uses: `xledger` (`X-XL-Webhook-Signature` and `Date` within 15 min; secret is base64url), `hubspot_v1` (`X-HubSpot-Signature`), `hubspot_v2` (`X-HubSpot-Signature-v2`), `hubspot_v3` (`X-HubSpot-Signature-v3` and `X-HubSpot-Request-Timestamp` within 5 min), `tripletex` (`Authorization: Bearer`, JSON), `jobbnorge` (`X-Jobbnorge-Signature`), `visma_bnxt` (`x-vwd-signature-v1`; secret is base64), `api_key` (`X-Api-Key`, JSON). Otherwise the vault value is the secret text. Any other provider is 400. Each legacy POST starts a run.

## Failures

A status other than `active` is 409 `event is not active` (unset still runs). `rm` on a map stops that block. `rm` on the event makes the URL 404.

400 `invalid id` (not a UUID), empty or non-JSON body, or scheme/path mismatch. 401 `invalid signature` (missing, outside 5 minutes, or another key). 404 unknown id. 409 no active mapped block, or the signed message is in flight. 422 schema mismatch. 500 `invalid event key configuration` (key outside this tenant, or the value does not base64-decode). 503 `webhook secret unavailable`. 502 broker or config database down.

`cat /config/events/<event_id>` and `ls /config/maps/workflow-events` (clone and pipeline maps too) show the wiring.
