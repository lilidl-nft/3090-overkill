The package aioloop in this repository is our maintained event loop library. Its full source is included below. Production users report four independent defects:

1. Sometimes an item sits in a queue while a consumer waits forever. It happens under load when another consumer is cancelled at the wrong moment.
2. A stream reader waiting for a multi-byte delimiter occasionally never finds it, although the peer sent it. It depends on how the network splits the data.
3. After tasks are cancelled under contention, a semaphore admits fewer holders than configured, and eventually none.
4. Code guarded by a timeout raises CancelledError to its caller instead of TimeoutError.

Review the source, find the root cause of each defect and fix it with minimal edits inside aioloop/. Work only from this repository: do not look at or compare with any other Python installation or the standard library's source. Verify each fix with a short script. Do not commit.
