# Repository ownership

Caddy, Compose and cloud-access configuration are maintained source. The Pi's untracked .env owns Route 53 credentials. Never commit credentials, private keys, Caddy state, backup files or Cache. Preserve existing dirty work and integrate the current configured upstream before normal delivery. The original proxy stays on 8443 and the downloader and VPN containers retain their configuration. Cloud SSH can add a scoped ingress redirect and separate loopback listener; its rollback must restore direct 443 forwarding.
