# Getting Started with Acme Cloud

Welcome! This guide takes you from sign-up to your first successful API call.

## 1. Create Your Workspace

After signing up, name your workspace and invite teammates under
**Settings → Members**. The person who creates the workspace becomes its Owner.

## 2. Generate an API Key

Go to **Settings → API Keys → Create key**. Copy the key immediately — it is shown
only once. Store it as an environment variable, never in source control.

## 3. Make Your First Request

```
curl https://api.acmecloud.com/v1/ping \
  -H "Authorization: Bearer $ACME_API_KEY"
```

A `200 OK` with `{"status":"ok"}` confirms your key works.

## 4. Explore the Dashboard

The dashboard's home tab shows usage, recent API activity, and quick links to
Integrations, Webhooks, and Billing. New accounts start on the Free plan with a
generous monthly quota; upgrade any time under Billing.

## 5. Next Steps

- Connect a database under **Integrations → Databases**.
- Subscribe to events with **Webhooks**.
- Review rate limits before going to production.

If you get stuck, the in-app help widget and our documentation cover most setup
questions.
