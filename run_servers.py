"""Start every MCP server in config.MCP_SERVERS, each in its own process.

    python run_servers.py               # start all five
    python run_servers.py finance-mcp   # start only the ones you name

Each server's output goes to logs/<name>.log. Ctrl+C stops them all.
"""

import importlib.util
import socket
import subprocess
import sys
import time

from config import MCP_HOST, MCP_SERVERS, ROOT

LOG_DIR = ROOT / "logs"
STARTUP_TIMEOUT_S = 20


def port_open(port: int) -> bool:
    with socket.socket() as sock:
        sock.settimeout(0.3)
        return sock.connect_ex((MCP_HOST, port)) == 0


def main(names: list[str]) -> int:
    sys.stdout.reconfigure(line_buffering=True)   # show progress even when output is redirected
    unknown = [n for n in names if n not in MCP_SERVERS]
    if unknown:
        print(f"Unknown server(s): {', '.join(unknown)}. Known: {', '.join(MCP_SERVERS)}")
        return 2
    LOG_DIR.mkdir(exist_ok=True)

    procs: dict[str, tuple[subprocess.Popen, int]] = {}
    for name in names or list(MCP_SERVERS):
        module, port = MCP_SERVERS[name]["module"], MCP_SERVERS[name]["port"]
        if importlib.util.find_spec(module) is None:
            print(f"  skip  {name:<18} {module.replace('.', '/')}.py does not exist")
            continue
        if port_open(port):
            print(f"  skip  {name:<18} port {port} is already in use (already running?)")
            continue
        log = open(LOG_DIR / f"{name}.log", "w")
        proc = subprocess.Popen([sys.executable, "-m", module], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        procs[name] = (proc, port)

    deadline = time.time() + STARTUP_TIMEOUT_S
    pending = dict(procs)
    while pending and time.time() < deadline:
        for name, (proc, port) in list(pending.items()):
            if proc.poll() is not None:
                print(f"  FAIL  {name:<18} exited with code {proc.returncode}, see logs/{name}.log")
                del pending[name], procs[name]
            elif port_open(port):
                print(f"  up    {name:<18} http://{MCP_HOST}:{port}/mcp")
                del pending[name]
        time.sleep(0.2)
    for name in pending:
        print(f"  ???   {name:<18} not listening after {STARTUP_TIMEOUT_S}s, see logs/{name}.log")

    if not procs:
        print("Nothing running.")
        return 1
    print("\nServers running. Ctrl+C to stop.")
    try:
        while True:
            for name, (proc, _) in list(procs.items()):
                if proc.poll() is not None:
                    print(f"  died  {name:<18} exit code {proc.returncode}, see logs/{name}.log")
                    del procs[name]
            if not procs:
                return 1
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        for proc, _ in procs.values():
            proc.terminate()
        for proc, _ in procs.values():
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
