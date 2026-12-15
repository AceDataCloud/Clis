# MAGI CLI

Generate a MAGI-2 video from text, frames or reference media, then retrieve the MP4 by its original task ID. A four-second video costs 3.52 Credits at list price. Queries are free.

Install the MAGI CLI from its public repository with `python -m pip install "git+https://github.com/AceDataCloud/MagiCli.git"`. Both `magi-cli` and `magi` run the same commands. Copy your key from [Applications](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen) and set `ACEDATACLOUD_API_TOKEN`.

```bash
magi-cli models
magi generate --prompt 'A blue paper boat drifting across a pond' --duration 4 --no-audio
magi wait "$TASK_ID"
magi task --trace-id "$TRACE_ID"
magi tasks "$TASK_ID" "$SECOND_ID"
```

For frame control, use `--first-frame-url` and optionally `--last-frame-url`. For references, repeat `--image-url`, `--video-url` or `--audio-url`. Supply publicly readable HTTPS URLs. Save the receipt before polling. A timeout can be resumed with `magi wait`.

[API reference](https://platform.acedata.cloud/documents/magi-videos?utm_source=github&utm_medium=referral&utm_campaign=evergreen)
