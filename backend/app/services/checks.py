"""Allowlisted, deterministic verification checks run by the SERVER.
Only results from here can promote a memory to `verified`. No LLM judgement, no shell execution."""
from dataclasses import dataclass, field
from urllib.parse import urlparse, urlunparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}


@dataclass
class CheckResult:
    check_id: str
    passed: bool
    output: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"check_id": self.check_id, "passed": self.passed, "output": self.output}


def _db_services(config: dict) -> dict[str, set[int]]:
    out = {}
    for name, svc in (config.get("services") or {}).items():
        if str(svc.get("image", "")).startswith("postgres"):
            ports = set()
            for m in svc.get("ports", []):
                ports.add(int(str(m).split(":")[-1]))
            out[name] = ports or {5432}
    return out


def check_compose_db_url(config: dict) -> CheckResult:
    """Static check of DATABASE_URL against a docker-compose-like config, using Docker networking rules:
    inside the compose network a service is reached by SERVICE NAME on the CONTAINER port."""
    problems: list[str] = []
    try:
        u = urlparse(config["env"]["DATABASE_URL"])
        host, port = u.hostname or "", u.port or 5432
    except Exception as e:  # malformed input is a failed check, not a crash
        return CheckResult("compose_db_url", False, {"problems": [f"unparseable config: {e}"]})
    dbs = _db_services(config)
    if not dbs:
        problems.append("no postgres service found in compose config")
    if host in LOOPBACK:
        problems.append(f"host '{host}' resolves to the calling container itself, not the database container")
    elif host not in (config.get("services") or {}):
        problems.append(f"host '{host}' is not a compose service name {sorted((config.get('services') or {}))}")
    elif host in dbs and port not in dbs[host]:
        problems.append(f"port {port} is not a container port of '{host}' (container ports {sorted(dbs[host])}); "
                        "host-mapped ports are not valid inside the compose network")
    return CheckResult("compose_db_url", not problems, {"host": host, "port": port, "problems": problems})


def check_quote_in_source(data: dict) -> CheckResult:
    norm = lambda s: " ".join(str(s).split()).lower()
    ok = bool(data.get("quote")) and norm(data["quote"]) in norm(data.get("source", ""))
    return CheckResult("quote_in_source", ok, {"quote_found": ok})


CHECKS = {"compose_db_url": check_compose_db_url, "quote_in_source": check_quote_in_source}


def run_check(check_id: str, data: dict) -> CheckResult:
    if check_id not in CHECKS:
        raise ValueError(f"Unknown check '{check_id}'. Allowed: {sorted(CHECKS)}")
    return CHECKS[check_id](data)


# --- remediation rules (generalisable procedures stored in memories as solution_data.rule) ---
def set_host_port(url: str, host: str, port: int) -> str:
    u = urlparse(url)
    auth = u.netloc.rsplit("@", 1)[0] + "@" if "@" in u.netloc else ""
    return urlunparse(u._replace(netloc=f"{auth}{host}:{port}"))


def rule_use_service_name_and_container_port(config: dict) -> dict | None:
    dbs = _db_services(config)
    if not dbs:
        return None
    name = sorted(dbs)[0]
    new = {**config, "env": {**config["env"]}}
    new["env"]["DATABASE_URL"] = set_host_port(config["env"]["DATABASE_URL"], name, sorted(dbs[name])[0])
    return new


RULES = {"use_service_name_and_container_port": rule_use_service_name_and_container_port}


def identify_rule(before: dict, after: dict) -> str | None:
    for name, fn in RULES.items():
        if fn(before) == after:
            return name
    return None
