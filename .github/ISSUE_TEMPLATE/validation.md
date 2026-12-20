---
name: Report a false alarm, missed check or integration result
about: Share a reproducible problem or feedback from trying the CLI or Action
---

Please use invented names and small examples. Leave out private logs, test IDs, filesystem paths, traces, tokens and raw reports. For sensitive problems, use [private reporting](https://github.com/Pixel-k/playwright-shard-check/security/advisories/new).

### What happened?

What did you expect? What happened instead? If you saw an unexpected pass, which test, shard or suite was missing?

### What did you run?

- Checker version (`--version`) or Action commit
- Playwright, Python and OS versions
- Minimal CLI command or Action inputs
- Planned shards, named jobs or setup companions, and which ZIPs actually arrived
- Relevant filters, retry settings or partial job reruns

### How did the pipeline respond?

Include the CLI exit code or the Action's `complete` and `issue-count` outputs. Did the original test jobs or Playwright's merge step catch the problem? What would have made the result easier to understand?
