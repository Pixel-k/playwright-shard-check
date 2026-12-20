# Safe operation

Run the checker on trusted reports in a low-privilege job. Never use privileged pull_request_target jobs to execute untrusted checkout code. Pin the Action to a reviewed commit and use minimal token permissions.

The CLI reads local files and does not download dependencies, execute report code, write extracted resources or upload data. The developer replays and example workflow separately fetch public inputs and invoke Playwright. Native merging is a separate operation.

The [reader limits](docs/FORMAT.md) do not bound every resource, including ZIP directory metadata, file counts, JSON memory use or filesystem races. Never treat this as a sandbox or signature verifier. Keep input directories private and stable while checking. Logs and JSON can include filenames. Do not share traces, recorded requests, report ZIPs or private identifiers in public issues.

Use [GitHub private vulnerability reporting](https://github.com/Pixel-k/playwright-shard-check/security/advisories/new) for sensitive problems.
