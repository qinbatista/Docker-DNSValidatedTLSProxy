# TLS proxy

Caddyfile and compose.yaml own the existing la.qyp.life:8443 listener and video-url-download upstream. Preserve Route 53 DNS-01, public CA verification, HTTP/1.1 and HTTP/2, and the original network. Add SSH path routing before the downloader catch-all. Reload only after Caddy validation. The Caddy data/config volumes are durable runtime state and are not task scratch.
