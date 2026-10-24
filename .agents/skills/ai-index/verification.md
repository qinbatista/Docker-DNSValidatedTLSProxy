# Verification

Use [the testing skill](../testing-skill/SKILL.md). Run existing contract checks without bytecode output. For cloud access, validate Caddy/Compose/HAProxy, then exercise a real trusted WSS connection and SSH host verification. Verify the supplied public key is accepted, the SSH-only destination restriction rejects another target, and the downloader and VPN backend remain reachable. Distinguish transport checks, public-key offer acceptance and complete private-key authentication. Never claim execution in a cloud VM from a local test. Never weaken certificate or host-key checks.
