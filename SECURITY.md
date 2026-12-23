# Security

`local-take` writes only under its own folder, passes a prompt as one argument and never through a
shell, and uses the network only in `setup`, which installs a fixed engine commit and compares every
model file with a pinned checksum. An agent using the MCP tools cannot choose where a clip is written
or point at another engine or model. See [Limitations and security](docs/limitations-and-security.md).

## Reporting a vulnerability

Please report security problems privately, through GitHub's "Report a vulnerability" button on the
repository's Security tab. Please do not open a public issue. You can expect a reply within a week.
