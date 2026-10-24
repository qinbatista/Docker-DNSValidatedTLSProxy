"""Own only the Linux mypi HTTPS ingress redirect and its exact firewall rules."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys

TABLE = "mypi_cloud_https"
COMMENT = "mypi-cloud-https"
FILTER_RULE = ["-i", "eth0", "-p", "tcp", "--dport", "14443", "-m", "conntrack", "--ctstate", "DNAT", "--ctorigdstport", "443", "-m", "comment", "--comment", COMMENT, "-j", "ACCEPT"]


def run(arguments, **options):
    return subprocess.run(arguments, capture_output=True, text=True, timeout=15, **options)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["apply", "remove", "status"])
    action = parser.parse_args().action
    if sys.platform != "linux" or os.geteuid() != 0:
        raise SystemExit("This ingress owner requires the declared Linux Pi runtime and root.")
    tools = {name: shutil.which(name) for name in ["nft", "iptables", "ip6tables"]}
    if not all(tools.values()):
        raise SystemExit("nft, iptables and ip6tables are required.")
    current = run([tools["nft"], "list", "table", "inet", TABLE])
    exists = current.returncode == 0
    if current.returncode and "No such file or directory" not in current.stderr:
        raise RuntimeError(current.stderr.strip())
    if action == "status":
        print(json.dumps({"table_exists": exists, "rules": current.stdout}))
        return
    if action == "remove":
        if exists:
            run([tools["nft"], "delete", "table", "inet", TABLE], check=True)
        for name in ["iptables", "ip6tables"]:
            while run([tools[name], "-w", "5", "-C", "INPUT", *FILTER_RULE]).returncode == 0:
                run([tools[name], "-w", "5", "-D", "INPUT", *FILTER_RULE], check=True)
        print("Removed only the cloud HTTPS redirect and its exact filter rules.")
        return
    with socket.create_connection(("127.0.0.1", 14443), timeout=5):
        pass
    rules = ("delete table inet " + TABLE + "\n" if exists else "") + f"""table inet {TABLE} {{
 chain prerouting {{
  type nat hook prerouting priority -101; policy accept;
  iifname "eth0" fib daddr type local tcp dport 443 counter redirect to :14443 comment "{COMMENT}"
 }}
}}
"""
    run([tools["nft"], "-c", "-f", "-"], input=rules, check=True)
    added = []
    try:
        for name in ["iptables", "ip6tables"]:
            check = run([tools[name], "-w", "5", "-C", "INPUT", *FILTER_RULE])
            if check.returncode == 1:
                run([tools[name], "-w", "5", "-I", "INPUT", "1", *FILTER_RULE], check=True)
                added.append(name)
            elif check.returncode:
                raise RuntimeError(check.stderr.strip())
        run([tools["nft"], "-f", "-"], input=rules, check=True)
    except Exception:
        for name in reversed(added):
            run([tools[name], "-w", "5", "-D", "INPUT", *FILTER_RULE], check=True)
        raise
    print("Inbound eth0 TCP 443 now uses the SNI router; existing VPN forwarding remains the default.")


if __name__ == "__main__":
    main()
