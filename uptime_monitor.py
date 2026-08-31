"""Check whether configured HTTP services are available."""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class Service:
    name: str
    url: str


@dataclass(frozen=True)
class CheckResult:
    service: Service
    is_up: bool
    detail: str


def load_services(config_path: Path) -> list[Service]:
    with config_path.open(encoding="utf-8") as config_file:
        config = json.load(config_file)

    entries = config.get("services", config) if isinstance(config, dict) else config
    if not isinstance(entries, list):
        raise ValueError("configuration must be a list or contain a 'services' list")

    services = []
    for entry in entries:
        if isinstance(entry, str):
            services.append(Service(entry, entry))
        elif isinstance(entry, dict) and isinstance(entry.get("url"), str):
            services.append(Service(str(entry.get("name", entry["url"])), entry["url"]))
        else:
            raise ValueError("each service must be a URL string or an object with a 'url'")
    return services


def check_service(service: Service, timeout: float) -> CheckResult:
    start = time.monotonic()
    request = Request(service.url, method="GET", headers={"User-Agent": "site-uptime-monitor"})
    try:
        with urlopen(request, timeout=timeout) as response:
            status = response.status
        elapsed_ms = round((time.monotonic() - start) * 1000)
        return CheckResult(service, 200 <= status < 400, f"HTTP {status} ({elapsed_ms} ms)")
    except HTTPError as error:
        return CheckResult(service, False, f"HTTP {error.code}")
    except (URLError, OSError, ValueError) as error:
        return CheckResult(service, False, str(error.reason if isinstance(error, URLError) else error))


def check_services(services: Iterable[Service], timeout: float) -> list[CheckResult]:
    return [check_service(service, timeout) for service in services]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check HTTP service uptime.")
    parser.add_argument("--url", action="append", default=[], help="Service URL to check; repeat for each service")
    parser.add_argument("--config", type=Path, help="JSON file listing services")
    parser.add_argument("--timeout", type=float, default=10, help="Request timeout in seconds (default: 10)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.timeout <= 0:
        print("--timeout must be greater than zero", file=sys.stderr)
        return 2

    try:
        services = ([Service(url, url) for url in args.url] +
                    (load_services(args.config) if args.config else []))
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Invalid configuration: {error}", file=sys.stderr)
        return 2

    if not services:
        print("Specify at least one --url or --config", file=sys.stderr)
        return 2

    results = check_services(services, args.timeout)
    for result in results:
        print(f"{'UP' if result.is_up else 'DOWN'} {result.service.name}: {result.detail}")
    return 0 if all(result.is_up for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
