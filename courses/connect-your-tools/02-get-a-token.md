---
title: Get a token
---
# Get a token

1. Ask the platform team for an OAuth client (`client_id`, `client_secret`) on
   your tenant.
2. Check that your tenant's AI profile grants the tools you need.
3. Keep the secret in your keychain or vault, never in a repository.

```bash
export COMMONS_JWT=$(printf '%s' "$CLIENT_SECRET" | curl -sS --fail {{IDP}}/oauth/token/ \
  -d grant_type=client_credentials --data-urlencode "client_id=$CLIENT_ID" \
  --data-urlencode "client_secret@-" | jq -r .access_token)
```

Tokens last **one hour**. Run it again before a session.
