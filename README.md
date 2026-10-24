# DNS-validated TLS proxy for `qyp.life`

This is a separate Docker Compose project for the existing `video-url-download` service. It builds Caddy with the Route 53 DNS module, obtains a certificate for `la.qyp.life` through ACME DNS-01, and proxies only `la.qyp.life` to `video-url-download:8787` over that service's existing Docker network.

It does not change, recreate, or attach configuration to the upstream container. It does not bind host port `443`. The public endpoint is deliberately `https://la.qyp.life:8443`, with a direct `8443`-to-`8443` mapping.

HTTP-to-HTTPS redirects are disabled because this proxy intentionally publishes only port `8443`; the Pi's existing port-80 and port-443 services remain independent.

## Requirements

- The existing `video-url-download_default` Docker network and `video-url-download` container must already exist on the Pi.
- `la.qyp.life` must have a public A/AAAA record pointing to the Pi, and the Pi/router firewall must allow TCP `8443`.
- The Route 53 principal in `.env` needs permission to create and remove the temporary `_acme-challenge.qyp.life` TXT record. Do not put those credentials in GitHub or in this repository.
- The GitHub repository must allow the Actions `GITHUB_TOKEN` to publish packages, or the image package must be granted write access to this repository.

## Pi deployment

From this project directory on the Pi:

```text
cp .env.example .env
# Edit .env with the restricted Route 53 credentials.
docker compose pull
docker compose up -d
docker compose ps
```

The separate Compose project joins the already-existing `video-url-download_default` network as an external network. If that network is absent, Compose stops before it creates the proxy container; it never creates a replacement network or changes the upstream service.

Use `docker compose logs proxy` to confirm the DNS-01 certificate issuance. Test the live endpoint with:

```text
curl --fail --silent --show-error --head https://la.qyp.life:8443/health
```

## Image publication

Pushing `main` runs `.github/workflows/publish-image.yml`, which produces a single GHCR manifest for `linux/amd64` and `linux/arm64`. The Pi pulls the ARM64 variant automatically.

## Local checks

The static contract check does not require Docker:

```text
python3 -m unittest discover -s tests -v
```

On Windows PowerShell, use `py -3 -m unittest discover -s tests -v`. A Docker host can additionally run `docker compose config` and `docker build --platform linux/arm64 .`.

## Codex Cloud SSH over HTTPS

Cloud runtimes that cannot make raw SSH connections can use the original SSH key over trusted HTTPS/WebSocket on port 443. The tunnel is restricted to the Pi SSH service; the server still verifies the SSH key and the client pins the SSH host key. No SSH private key is uploaded or replaced.

The original Caddy container remains on 8443, and the downloader and Xray containers retain their configuration. The optional ingress component listens on 14443 and redirects only inbound eth0 TCP 443. SNI la.qyp.life goes to the existing trusted TLS endpoint; all other SNI goes to the unchanged local Xray listener. Existing tracked connections and UDP are untouched.

Deploy on the fixed Linux Pi runtime:

```text
sudo python3 -B cloud-access/publish.py
sudo docker compose -f compose.yaml -f compose.cloud.yaml up -d cloud-ssh-tunnel cloud-https-ingress cloud-ssh-files
sudo docker exec la-dns-tls-proxy caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
sudo docker exec la-dns-tls-proxy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
sudo install -m 0644 cloud-access/mypi-cloud-https.service /etc/systemd/system/mypi-cloud-https.service
sudo systemctl daemon-reload
sudo systemctl enable --now mypi-cloud-https.service
```

In the Linux cloud task, run the installer with the original matching private key present in its ~/.ssh directory or SSH agent:

```text
python3 -c 'import urllib.request; exec(compile(urllib.request.urlopen("https://la.qyp.life/cloud/client.py").read(), "mypi-cloud-client", "exec"))' --clone-to /workspace/yofaassets
```

Use --key /path/to/the/original/private-key if the key is stored elsewhere. The installer verifies the client binary hash, enables TLS verification, preserves the previous SSH configuration and checks a real SSH login before cloning. It uses the configured HTTP proxy when present. Allow la.qyp.life in the cloud environment network policy. A server-side or local test does not prove access from another cloud VM.

Rollback only the ingress redirect with `sudo systemctl disable --now mypi-cloud-https.service`; removing the owned rules restores direct forwarding to the original 443 service. Stop the three added containers only when no client is using them. Their public client files under /var/lib/mypi-cloud-access/public are runtime deliverables, not disposable task output.
