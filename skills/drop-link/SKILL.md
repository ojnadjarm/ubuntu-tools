---
name: drop-link
description: Give him a file, video, build or web page as a checked https link. Use for "drop", "~/drop/tNN", "send him a link", or testing a web build on his phone or PC.
allowed-tools: Bash(drop-link:*), Bash(~/agents/bin/drop-link:*)
---

# drop-link

```bash
drop-link <file|folder> t72              # puts it in ~/drop/t72/, prints the https link, checks that it opens
drop-link ~/drop/t65/atelier/index.html  # already there: prints and checks the link
```

- Send the link it prints. On plain http WebGPU silently disappears and he would judge the fallback.
- A web page: drop its folder, with `index.html`. The folder's name is in the link, so name it well. Other files download.
- A dropped file is the same file on disk: your next local build changes what he is looking at. Drop a copy of a build.
- There is no login: nothing private goes in. Keep your original elsewhere; the drop is a hand-off, not storage.
- ailearning has its own site: `.local/drop.sh` in its repo.
- Exit 1 means the link does not open: look at `tailscale serve status` and `systemctl --user status drop.service`.
