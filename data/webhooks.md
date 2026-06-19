# Webhooks

Webhooks push real-time event notifications to a URL you control.

## Creating a Webhook

Under **Webhooks → Add endpoint**, enter an HTTPS URL and select the events to
subscribe to (for example `record.created`, `record.updated`, `sync.failed`).

## Verifying Signatures

Every webhook request includes an `X-Acme-Signature` header — an HMAC-SHA256 of the
raw request body using your endpoint's signing secret. Recompute the HMAC and
compare it to the header before trusting a payload. Reject requests that do not
match.

## Delivery and Retries

Your endpoint must respond with a `2xx` status within 10 seconds. Non-2xx
responses and timeouts are retried with exponential backoff for up to 24 hours.
After that the event is marked as failed and visible under the endpoint's
**Delivery log**.

## Best Practices

- Respond `200` immediately and process the event asynchronously.
- Use the event `id` to make handlers idempotent — the same event may be
  delivered more than once.
- Keep your signing secret out of source control.
