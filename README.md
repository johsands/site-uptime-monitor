# site-uptime-monitor

Check HTTP services from the command line and receive a non-zero exit code if
any service is unavailable.

```sh
python3 uptime_monitor.py --url https://example.com --url https://api.example.com/health
```

Services can also be kept in a JSON file:

```json
{
  "services": [
    {"name": "website", "url": "https://example.com"},
    {"name": "API", "url": "https://api.example.com/health"}
  ]
}
```

```sh
python3 uptime_monitor.py --config services.json --timeout 5
```

Responses with HTTP status codes from 200 through 399 are reported as `UP`;
other responses and connection failures are reported as `DOWN`.