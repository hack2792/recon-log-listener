# recon-log-listener

A minimal request logger used for authorised testing of webhook delivery and server-side fetch behaviour, on infrastructure Ali owns. It prints one JSON line per request with the method, path, client, headers and body, and counts repeat requests from the same client so a redirect-follow or a re-fetch is visible.

No data is persisted beyond the process log. No credentials are handled.

Run locally: `PORT=8080 python3 app.py`
