# Helper agent: sweep script

`ticket_sweep.py` is the deterministic check the helper agent runs twice a day (see
[docs/oversight-and-sweeps.md](../../docs/oversight-and-sweeps.md)). Addresses, hostnames and key names are
placeholders. Needs: a Paperclip agent key in `~/.hermes/profiles/<helper>/paperclip.env`
(`PAPERCLIP_API_KEY`, `PAPERCLIP_URL`) and, for the download check, a forced-command gate on the arr hosts
that prints a `## DOWNLOADS` section with lines starting `DL STALLED`.

Wire it to a Paperclip routine whose description says: run `ticket-sweep`; if the output is exactly
`ALL QUIET`, close the ticket and say nothing; otherwise send the first lines to the owner and close.
