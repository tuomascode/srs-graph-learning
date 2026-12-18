# Security

## Threat model

SRS Graph Learning is a **single-user local tool**. Both apps are meant to be reached only from the browser on the same machine:

- Both servers bind to `127.0.0.1` by default.
- There is **no authentication**. Anyone who can reach the ports can read and change your maps, because the APIs write to disk.
- The flash-card app runs on the Vite **development server**, which is not hardened for public networks.

So **do not expose either app to a network**: don't set `GRAPH_APP_HOST=0.0.0.0`, don't run Vite with `--host`, and don't put them behind a public reverse proxy. Use them on your own machine, or reach them over an SSH tunnel.

`GRAPH_APP_DEBUG=true` turns on the Flask/Werkzeug debugger, which can run arbitrary code. It is off by default; enable it only for development.

Within that model, file-serving routes are confined to the configured map folder. A request that tries to read or write outside it is a bug worth reporting.

## Reporting a vulnerability

Please report security issues privately via **GitHub's private vulnerability reporting**: the *Security* tab of this repository → *Report a vulnerability*. Do not open a public issue for them.

Include what you found, how to reproduce it, and the version or commit. This is a spare-time project, so there is no guaranteed response time, but reports are taken seriously and credited in the changelog unless you prefer otherwise.

Only the latest release is supported.
