# Rate Limits and Quotas

## Limits by Plan

| Plan | Requests / minute | Monthly quota |
| --- | --- | --- |
| Free | 60 | 50,000 |
| Pro | 600 | 5,000,000 |
| Enterprise | Custom | Custom |

Rate limits are applied per API key. Bursts above the per-minute limit are
rejected with `429 Too Many Requests`.

## Reading Rate-Limit Headers

Every response includes:

- `X-RateLimit-Limit` — your per-minute ceiling.
- `X-RateLimit-Remaining` — requests left in the current window.
- `Retry-After` — seconds to wait, present only on `429` responses.

## Handling 429 Responses

When you receive a `429`, pause for the number of seconds in `Retry-After`, then
retry. Implement **exponential backoff with jitter**: wait `2^attempt` seconds
plus a small random amount, capping the number of retries. This smooths traffic
and avoids synchronized retry storms.

## Avoiding Limits

- Cache responses that do not change often.
- Use bulk endpoints instead of many single-record calls.
- Spread scheduled jobs out rather than firing them all on the minute.

If your production workload consistently needs more throughput, contact sales
about an Enterprise plan with a custom limit.
