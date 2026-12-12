---
name: testing-skill
description: Validate TLS proxy contracts and real cloud SSH transport without changing repository data.
---

# Testing map

When TLS succeeds but a client still fails, report the hostname, client environment and last completed protocol step separately. Keep credentials and private key material out of the report.

| Purpose | Goal | Level | Relative owner | Runner |
| --- | --- | --- | --- | --- |
| Proxy contracts | Preserve existing DNS, ports and image contracts | 1 | tests/test_contract.py | python3 -B -m unittest discover -s tests -v |
| TLS and configuration | Validate actual Caddy, HAProxy and Compose configuration | 2 | Caddyfile, compose.cloud.yaml, cloud-access/haproxy.cfg | Native validate/config commands on the Pi |
| Cloud SSH transport | Trusted WSS, strict host key, public-key acceptance and restricted destination | 2 | cloud-access/client.py | Installed wstunnel client through the live HTTPS route |
| Ingress lifecycle | Preserve default VPN route and remove only owned rules | 2 | cloud-access/ingress.py | apply/remove and exact nft/filter readback on the Pi |

No test mutates stored Git objects. Output and disposable keys belong in the task Cache. Client testing in another VM does not prove access from the user's cloud task.
