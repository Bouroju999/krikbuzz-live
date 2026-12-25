# Architecture

```text
React (mobile-first)
  ├── REST: auth, matches, balls, predictions, leaderboard, chat, ask
  └── WebSocket: /ws?matchId=demo&since=<seq>
             |
          FastAPI
  ├── JWT auth + server-side fan/admin roles
  ├── SQLAlchemy persistence
  ├── per-delivery simulator + commentary worker
  ├── prediction scoring + chat moderation/rate limit
  └── WebSocket fan-out
             |
       PostgreSQL / SQLite dev
```

## Event contract
Every stored delivery has a monotonically increasing `seq` within a match. REST replay is `seq > since ORDER BY seq`. WebSocket messages contain `type=ball`, `seq`, innings/over/ball, batter/bowler, runs, extras, wicket, legal and commentary. Legal deliveries alone advance the over counter. Client keeps its last sequence and ignores duplicates.

## Reconnect correctness
The API persists deliveries before publishing. A production-grade reconnect protocol should establish a per-match subscription barrier: register the socket as buffering, read the durable event log after `since`, send replay in ascending order, then flush buffered events with `seq` greater than the replay high-water mark. This prevents a delivery committed during replay from being lost. The compact demo implementation sends REST-style replay on connect and clients deduplicate; add the barrier before claiming strict race-free replay at scale.

## Predictions
Unique constraint `(user_id, match_id, innings, over)` prevents duplicate picks. The API rejects picks after any delivery in that over exists. At over completion, actual runs map to `0-5`, `6-10`, `11+`; exact bucket earns 10, adjacent bucket earns 3, otherwise 0.

## AI safety
Commentary is generated only from delivery fields, with a deterministic fallback and never awaited by the live publisher in a provider-backed deployment. Ask-match queries use stored ball rows and only answer supported aggregates. Unsupported questions return an explicit refusal. Never ask an LLM to invent or estimate missing score data; calculate aggregates in SQL/Python and pass only verified facts to the model.

## Scaling to 100k fans
First bottlenecks: one process fan-out, database reads per connection, and connection memory. Use Redis Pub/Sub or NATS for cross-instance events; keep Postgres as durable event log; batch writes and maintain match aggregates; serve replay via indexed `(match_id, seq)`; deploy behind a WebSocket-aware load balancer; add backpressure, heartbeats, connection quotas and observability. For large fan-outs, shard match rooms and consider a managed realtime gateway.
