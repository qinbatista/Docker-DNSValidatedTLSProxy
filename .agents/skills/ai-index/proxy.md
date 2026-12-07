# TLS proxy

Caddyfile and compose.yaml own the existing la.qyp.life:8443 listener and video-url-download upstream. Preserve Route 53 DNS-01, public CA verification, HTTP/1.1 and HTTP/2, and the original network. Add SSH path routing before the downloader catch-all. Reload only after Caddy validation. The Caddy data/config volumes are durable runtime state and are not task scratch.

The exact `POST` and `PUT /api/developer-uploads` route streams archives to the internal S3 listener on port 9443 with TLS hostname verification. The S3 gateway owns upload-key scope, Drive placement and UUID receipts.
