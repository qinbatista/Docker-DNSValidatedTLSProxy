"""Install and use the SSH-only HTTPS transport in a Linux Codex Cloud VM."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys
import urllib.request

ORIGIN = "https://la.qyp.life"
PUBLIC_KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOsnmOq1wI7G5/bYcsvGXE9WrRYhaL5+DQCARI636IpC"
HOST_KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINA3Eu0NUfsNDc2IQjMdQRmEmlhzCTtsVIrxPvcxx1YO"
VERSION = "11.1.0"
START = "# BEGIN mypi cloud HTTPS"
END = "# END mypi cloud HTTPS"


def download(path):
    request = urllib.request.Request(ORIGIN + path, headers={"User-Agent": "mypi-cloud-access/1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=["install", "proxy"], default="install")
    parser.add_argument("--key", type=Path)
    parser.add_argument("--clone-to", type=Path)
    args = parser.parse_args()
    if sys.platform != "linux":
        raise SystemExit("This installer targets the Linux Codex Cloud runtime.")
    state = Path.home() / ".local" / "share" / "mypi-cloud-access"
    binary = state / "wstunnel"
    if args.action == "proxy":
        environment = os.environ.copy()
        environment["NO_COLOR"] = "true"
        if not environment.get("HTTP_PROXY"):
            proxy = environment.get("HTTPS_PROXY") or environment.get("https_proxy") or environment.get("http_proxy")
            if proxy:
                environment["HTTP_PROXY"] = proxy
        command = [str(binary), "client", "--log-lvl", "OFF", "--tls-verify-certificate", "--connection-retry-max-backoff", "8s", "--http-upgrade-path-prefix", "codex-ssh", "-L", "stdio://host.docker.internal:22", "wss://la.qyp.life"]
        os.execvpe(str(binary), command, environment)
    ssh = shutil.which("ssh")
    keygen = shutil.which("ssh-keygen")
    if not ssh or not keygen:
        raise SystemExit("OpenSSH client and ssh-keygen are required in the cloud environment.")
    architecture = {"x86_64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(platform.machine().lower())
    if architecture is None:
        raise SystemExit("Unsupported Linux cloud architecture: " + platform.machine())
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    manifest = json.loads(download("/cloud/manifest.json"))
    record = manifest["linux_" + architecture]
    payload = download(record["path"])
    if hashlib.sha256(payload).hexdigest() != record["sha256"]:
        raise SystemExit("The downloaded tunnel binary did not match its pinned hash.")
    candidate = state / "wstunnel.new"
    candidate.write_bytes(payload)
    candidate.chmod(0o700)
    subprocess.run([str(candidate), "--version"], check=True, timeout=10, env={**os.environ, "NO_COLOR": "true"})
    candidate.replace(binary)
    helper = state / "client.py"
    helper.write_bytes(download("/cloud/client.py"))
    helper.chmod(0o700)
    directory = Path.home() / ".ssh"
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    candidates = [args.key.expanduser()] if args.key else [path for path in directory.iterdir() if path.is_file() and not path.name.endswith(".pub") and path.name not in ["config", "known_hosts", "authorized_keys"]]
    key = None
    for path in candidates[:60]:
        result = subprocess.run([keygen, "-y", "-P", "", "-f", str(path)], capture_output=True, text=True, timeout=5)
        if result.returncode == 0 and " ".join(result.stdout.split()[:2]) == PUBLIC_KEY:
            key = path.resolve()
            break
    if key is None:
        agent = shutil.which("ssh-add")
        if agent:
            result = subprocess.run([agent, "-L"], capture_output=True, text=True, timeout=5)
            if any(" ".join(line.split()[:2]) == PUBLIC_KEY for line in result.stdout.splitlines()):
                key = state / "cloud-key.pub"
                key.write_text(PUBLIC_KEY + "\n")
    if key is None:
        raise SystemExit("The matching private key or SSH agent identity is absent. The public key alone cannot sign SSH authentication. Keep the original cloud key and rerun with --key /its/private/key/path.")
    known = state / "known_hosts"
    known.write_text("[la.qyp.life]:1022 " + HOST_KEY + "\n")
    known.chmod(0o600)
    config = directory / "config"
    old = config.read_text() if config.exists() else ""
    if START in old:
        first, tail = old.split(START, 1)
        if END not in tail:
            raise SystemExit("Incomplete existing mypi cloud SSH configuration; left unchanged.")
        old = first + tail.split(END, 1)[1].lstrip("\n")
    proxy = shlex.join([sys.executable, str(helper), "proxy"])
    block = f"""{START}
Host la.qyp.life mypi-cloud-git
    User git
Host mypi mypi-cloud
    User qin
Host la.qyp.life mypi-cloud-git mypi mypi-cloud
    HostName la.qyp.life
    Port 1022
    IdentityFile "{key}"
    IdentitiesOnly yes
    ProxyCommand {proxy}
    ProxyJump none
    HostKeyAlias [la.qyp.life]:1022
    UserKnownHostsFile "{known}"
    StrictHostKeyChecking yes
    ConnectTimeout 20
    ServerAliveInterval 30
{END}

"""
    backup = state / "ssh-config.before-https"
    if not backup.exists():
        backup.write_text(old)
        backup.chmod(0o600)
    replacement = directory / "config.mypi-new"
    replacement.write_text(block + old)
    replacement.chmod(0o600)
    replacement.replace(config)
    result = subprocess.run([ssh, "-T", "-o", "BatchMode=yes", "mypi", "true"], timeout=45)
    if result.returncode:
        raise SystemExit("Cloud SSH test failed; configuration and exact previous config remain available under " + str(state))
    print("SSH over HTTPS verified with the original codex-cloud-yofaassets key.")
    if args.clone_to:
        git = shutil.which("git")
        if not git:
            raise SystemExit("Git is required to download the project.")
        subprocess.run([git, "clone", "ssh://git@la.qyp.life:1022/GitRepository/yofaassets.git", str(args.clone_to)], check=True)
        print("Project downloaded to " + str(args.clone_to.resolve()))


if __name__ == "__main__":
    main()
