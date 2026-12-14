# Security notes

This repository is public by design. Before publishing, everything was written or rewritten to remove:

- IP addresses, hostnames, VM/container ids and network layout
- credentials, tokens, keys, vault material, account names and login emails
- personal and household details
- configuration files of the real homelab (those live in a private GitLab repo)

Scripts under `examples/` were derived from working production scripts and then rewritten with
placeholder hosts (`paperclip.lan`, `gpu-box.lan`) and environment variables. They are intended as
reference implementations, so review and adapt them to your environment before running them.

If you find something that shouldn't be here, please open an issue.
