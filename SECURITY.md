# Safe operation

Run the checker on trusted reports in a low-privilege job. Never use privileged pull_request_target jobs to execute untrusted checkout code. Pin the Action to a reviewed commit and use minimal token permissions.

Report checks read local files without downloading dependencies, executing report code, extracting resources or uploading data.

**Run `--discover` only in a trusted producer checkout.** It invokes your installed Node.js and Playwright. [Listing tests](https://playwright.dev/docs/test-cli) loads configuration, imports tests and can run project code with the producer's permissions. Use trusted selectors, fail the job on a discovery error and store plans outside the ZIP directory. The Action never runs discovery.

The [partial rerun example](docs/RERUNS.md) uses a separate staging step with `actions: read`. Keep the staging script and job history under your control. Do not run scripts from downloaded report artifacts. The developer replays and example workflow separately fetch public inputs and invoke Playwright. Native merging is a separate operation.

The [reader limits](docs/FORMAT.md) do not bound every resource, including ZIP directory metadata, file counts, JSON memory use or filesystem races. Never treat this as a sandbox or signature verifier. Keep input directories private and stable while checking. Logs and JSON can include filenames. Do not share traces, recorded requests, report ZIPs or private identifiers in public issues.

Use [GitHub private vulnerability reporting](https://github.com/Pixel-k/playwright-shard-check/security/advisories/new) for sensitive problems.
