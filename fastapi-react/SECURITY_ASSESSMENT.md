# NetPulse Security Assessment

This is a local learning application. The checks below describe the current source behavior; they are not a production security certification.

| Area | Assessment |
| --- | --- |
| Authentication | Bearer JWT login is implemented. Passwords use Argon2 hashes and unknown-user login performs a dummy verification. Missing, invalid, expired, inactive-user, and tampered-token cases are tested. |
| Authorization | Current active user and role are loaded from SQLite on each request. Admin-only device registration/status updates and viewer read access are tested. |
| Validation | Pydantic validates IDs, device type, status, IPv4, and query bounds. SQLite adds device/status/role checks and uniqueness constraints. |
| SQL access | SQLAlchemy expressions parameterize filters. Analytics uses aggregation, inner/left joins, `HAVING`, and a latest-alert subquery. SQLite query plans can be inspected with the included script. |
| Browser rendering | React renders API strings as text and does not use unsafe HTML injection. JWTs and passwords are not stored in local or session storage. |
| Error handling | Invalid credentials return generic 401 responses; insufficient role returns 403; domain errors map to 404/409. Unexpected errors return a generic body and a safe structured log event. |
| Secrets | `JWT_SECRET_KEY` and demo passwords are read from ignored `.env`; there is no production signing-key fallback. Do not commit `.env`. |
| Logging | JSON application events include request IDs and safe event fields. Bodies, query strings, password values and token values are not logged. Exact sensitive keys are redacted as a backstop. |
| CORS and headers | CORS is restricted to configured local Vite origins. Responses set `nosniff`, `DENY`, and `strict-origin-when-cross-origin`. |

## Known limitations

The demo uses local HTTP, has no MFA, refresh-token rotation, token revocation, password reset, production rate limiting, or hardened deployment configuration. SQLite and the synchronous ORM are for the learning workload. Before deployment, use HTTPS, managed secrets, operational monitoring, backup/restore procedures, dependency review, and a production-grade identity/security review.