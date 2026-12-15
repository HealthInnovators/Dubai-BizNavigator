# Step 14 — browser access policy

Credentialed CORS previously allowed every method and request header for configured origins. The shipped origins were explicit loopback addresses and protected endpoints use bearer tokens. P0 for wildcard methods/headers alone is unsupported by the inspected application. A wildcard origin supplied by a deployment was the more consequential misconfiguration.

Settings now accept explicit HTTP(S) origins through a list, environment JSON or comma-separated text. Development and testing retain their loopback defaults. Deployment defaults to no cross-origin access until BACKEND_CORS_ORIGINS is supplied. The middleware still permits credentials only through the configured origin policy. No production domain was assumed.

The router inventory contains GET, POST, PUT, PATCH and DELETE. Middleware answers OPTIONS preflights. authClient supplies Authorization and JSON Content-Type. bizClient uses multipart FormData and reads Content-Disposition. The streaming hook uses authenticated fetch and Accept for GET/POST event streams. Last-Event-ID permits standard reconnect preflights. Server-side event replay is outside this change. X-Trace-ID is consumed by observability middleware. Webhook signatures are server-to-server. Marketing lead forms use the marketing application's handlers. Browser authentication uses explicitly attached tokens. Route authorization and any future cookie-based CSRF controls remain separate responsibilities.

Changed config.py and main.py and added test_cors.py. Step 16 records the in-process middleware results. Live browser, upload storage and streaming workflow verification remain outstanding.
