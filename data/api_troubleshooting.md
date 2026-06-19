# API Troubleshooting Guide

This guide covers common issues when integrating with the Acme Cloud REST API.

## Authentication and Bearer Tokens

All API requests must be authenticated with a Bearer token. Pass your API key in
the HTTP `Authorization` header on every request:

```
Authorization: Bearer <YOUR_API_KEY>
Content-Type: application/json
```

The `Authorization` header is required on every endpoint except `/v1/health`.
Tokens are scoped to a single project. The header value must be the literal word
`Bearer`, a single space, and then the raw key — no quotes and no `Basic` prefix.

## 401 Unauthorized

A `401 Unauthorized` response means the request reached our servers but the
credentials were rejected. The most common causes are:

- A missing or malformed `Authorization` header (check for the `Bearer ` prefix).
- An API key that was rotated or revoked in the dashboard.
- Using a sandbox key against the production host, or vice versa.

To resolve a 401: generate a fresh key under **Settings → API Keys**, confirm the
header format above, and retry. Keys are shown only once at creation time.

## 403 Forbidden

A `403 Forbidden` means the token is valid but lacks permission for that resource.
Confirm the key's project matches the resource and that the required scope
(`read`, `write`, or `admin`) is enabled for the key.

## Required Headers

| Header | Required | Notes |
| --- | --- | --- |
| `Authorization` | Yes | `Bearer <key>` |
| `Content-Type` | For POST/PUT | Must be `application/json` |
| `X-Idempotency-Key` | Recommended | Prevents duplicate writes on retry |

## Connection and Timeout Errors

If requests hang or time out, verify you are calling `https://api.acmecloud.com`
(TLS 1.2+) and that outbound traffic to port 443 is not blocked by a firewall.
The default server-side timeout is 30 seconds.
