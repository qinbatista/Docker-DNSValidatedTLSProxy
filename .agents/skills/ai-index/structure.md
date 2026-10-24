# Structure

Dockerfile builds Caddy with Route 53 support. Caddyfile owns trusted TLS and path routing. compose.yaml owns the existing 8443 proxy and external downloader network. compose.cloud.yaml adds an SSH-only WebSocket server and a host-network SNI router. cloud-access owns the ingress lifecycle and Linux cloud client. Authentication remains inside SSH; the tunnel cannot select arbitrary destinations. Existing recovery instructions remain under skills/docker-disaster-recovery.
