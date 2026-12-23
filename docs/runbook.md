# Runbook: Supply Chain Agent

## Where things are

| What            | Where                                                                                            |
| --------------- | ------------------------------------------------------------------------------------------------ |
| App URL         | Azure portal → Container App `val-supply-agent` → Overview → Application Url (API docs at /docs) |
| Azure resources | Resource group `val-supply-agent-rg`, Canada Central                                             |
| Image registry  | `valsupplyagentacr`                                                                              |
| Secrets         | The Key Vault in `val-supply-agent-rg`                                                           |
| Traces          | Langfuse project `supply-chain-agent`                                                            |
| Deployments     | GitHub Actions, on every push to main                                                            |

## Is it healthy?

1. Open `/health`. It should return `{"status": "ok"}`. The first call after a quiet period can take about 30 seconds, because the app scales to zero.
2. Ask a question in `/docs` using the viewer key. It should answer within about 20 seconds.
3. Check that a matching trace appears in Langfuse.

## Deploy

Push to `main`. GitHub Actions runs the tests, then builds an image tagged with the commit SHA and updates the Container App.

## Roll back

Portal: Container App → **Edit and deploy** → set the image tag to the previous commit SHA → **Create**.

Or from the command line:
`az containerapp update --name val-supply-agent --resource-group val-supply-agent-rg --image valsupplyagentacr.azurecr.io/supply-agent:<previous-commit-sha>`

## Common failures

| Symptom                                      | Cause                                                             | Fix                                                                        |
| -------------------------------------------- | ----------------------------------------------------------------- | -------------------------------------------------------------------------- |
| `401 Invalid bearer token` from Anthropic    | Secret value wrong (it began with `=`, copied from the .env line) | Fix the secret in Key Vault, then deploy a new revision                    |
| A fixed secret still isn't picked up         | Key Vault reference pinned to an old version ID                   | The reference URL must end at the secret name; deploy a new revision       |
| `docker push` says authentication required   | ACR login token expired (lasts about 3 hours)                     | Run `az acr login --name valsupplyagentacr`; CI handles this automatically |
| `/ask` returns 401                           | Missing or wrong `x-api-key`                                      | Use the viewer or approver key                                             |
| First request is very slow                   | App scaled to zero                                                | Expected; set min replicas to 1 before demos                               |
| Policy search times out (local)              | Ollama loading the model                                          | Retry; batching and a longer timeout are in place                          |
| "Redacted possible prompt injection" in logs | A record contains text that looks like instructions               | Review that record at its source                                           |

## Check a secret safely

In the Container App console, run:
`python -c "import os; k=os.environ['ANTHROPIC_API_KEY']; print(k[:7], len(k))"`
This prints only the prefix and length, never the full key.

## Rotate an API key

1. Generate a new key: `python -c "import secrets; print(secrets.token_urlsafe(32))"`
2. In Key Vault, add a new version of the secret, pasting the value only
3. Deploy a new revision
4. Give the new key to its users, including the n8n credential

## Cost and teardown

- The app scales to zero when idle; the registry and Key Vault cost a few cents a day
- To delete everything: `az group delete --name val-supply-agent-rg`
