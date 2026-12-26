<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# Go sources

The frame codec of the DAQ transport mock (MIF-018), the probe that measures it,
and the checker of the Go documentation comments. Nothing here runs as a service.

## Layout

```text
go.mod                        module: github.com/anulum/scpn-mif-core/go
go/
├── cmd/
│   ├── daqmock_probe/        MIF-018 benchmark probe
│   └── doccheck/             documentation-comment checker
└── daqmock/                  MIF-018 frame codec
```

## Build

From the repository root:

```bash
go build ./...
go test ./...
```

## API documentation

From the repository root, enforce package and exported-declaration comments and
render every package through the native Go documentation tool:

```bash
go run ./go/cmd/doccheck ./go/...
for package in $(go list ./go/...); do go doc -all "$package" >/dev/null; done
```

The advisory polyglot workflow and the local preflight run both checks. The
generated output is intentionally ephemeral; the documented Go source remains
the canonical API contract.
