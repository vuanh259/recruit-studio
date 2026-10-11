# HM feedback normalization

Apply `python -m scripts.migrate` before starting this version. Migration 017
adds the PostgreSQL outbox and seeds jobs with existing rejected HM feedback.
No scores, decisions or original reason text are changed by the migration.

The manager-decision route inserts its outbox job in the same transaction as the
decision. Each API process starts one background worker. PostgreSQL row locking
with `SKIP LOCKED` coordinates workers. A job receives a token and a renewable
90-second lease; expired leases are recovered after a worker crashes. Writes are
fenced by that token and also compare the original HM feedback and JD skill
fingerprint. A new HM decision while a job is running leaves a new generation
pending, even if the previous worker finishes afterward.

AI normalization uses a 15-second provider timeout and one SDK retry. Queue
failures back off exponentially, up to five attempts, then remain `FAILED` for
inspection. Only the error class is stored. A new HM rejection resets the job.
Reads can enqueue missing normalization but never wait for an AI response.
Successful interpretations are persisted in the existing rejection-reason JSON;
client-supplied interpretations are discarded by the normal decision schema.

Inspect jobs in the configured workspace:

```sql
SELECT job_id, status, attempts, available_at, lease_until, last_error
FROM hm_normalization_jobs ORDER BY updated_at DESC;
```

After correcting a persistent provider/configuration problem, requeue a failed
job by its known job ID:

```sql
UPDATE hm_normalization_jobs
SET status='PENDING',attempts=0,available_at=now(),last_error=NULL
WHERE job_id='<job UUID>' AND status='FAILED';
```

The worker checks every ten seconds and is also notified after HM writes. Flags
are advisory: a model interpretation is not proof of missing ability. Existing
evidence, review decisions and score calculation remain authoritative. Exactly
once provider calls cannot be guaranteed when a process dies after receiving a
response; leases and fenced writes prevent a stale worker from saving afterward.

Validation: the service tests cover mapping validation, no synchronous AI on
reads, JD invalidation and optimistic writes. Additional live PostgreSQL checks
verified locking, rollback, lease recovery, fencing, retry and new feedback
generations in a disposable test schema.
