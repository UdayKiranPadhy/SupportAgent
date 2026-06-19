# Database Integration Guide

Acme Cloud connects to your external database to sync records. This guide covers
setup and resolving internal errors during integration.

## Configuring a Connection

Add a connection under **Integrations → Databases**. Supported engines are
PostgreSQL 12+, MySQL 8+, and SQL Server 2019+. You will provide a host, port,
database name, and a least-privilege service account with `SELECT` (and `INSERT`
if writing back) on the synced tables.

## Internal Errors During Sync

An `INTERNAL_ERROR` during a sync usually points to one of the following:

- **Connection pool exhaustion.** The connector opens up to 10 concurrent
  connections. If your database caps connections lower, raise the limit or reduce
  the connector's `max_connections` setting under the integration's advanced tab.
- **Schema drift.** If a synced table's columns changed (renamed or dropped), the
  mapping breaks and the job fails with an internal error. Re-run schema discovery
  from the integration page to refresh the column mapping.
- **Statement timeout.** Long-running queries past 60 seconds are cancelled.
  Add an index on the columns used for incremental sync (typically `updated_at`).
- **Transaction deadlocks.** Concurrent writes can deadlock. The connector retries
  deadlocked statements up to 3 times with backoff before surfacing the error.

## Diagnosing

1. Open **Integrations → Databases → [your connection] → Logs**.
2. Find the failed run and expand the error to see the underlying database error
   code and the SQL statement that failed.
3. Re-run schema discovery if columns changed; otherwise check connection limits
   and indexes as above.

If internal errors persist after these steps, export the run log and contact
technical support with the run ID.
