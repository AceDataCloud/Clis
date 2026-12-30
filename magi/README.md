# MAGI CLI

Generate a 1080p MAGI-2 video from text, frames or reference media. The CLI submits one task and lets you retrieve the resulting MP4 by its original task ID. Task queries are free.

## Quickstart

1. Sign in at [Applications](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen).
2. Open **General application**, choosing **Initialize General Application** if needed.
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Save the raw value in `ACEDATACLOUD_API_TOKEN` without `Bearer `.

![Earlier console layout with the application key controls](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) and [current MAGI pricing](https://platform.acedata.cloud/services/magi?tab=pricing&utm_source=github&utm_medium=referral&utm_campaign=evergreen).

Install `magi-pro-cli`. Both `magi` and `magi-cli` run the same commands. This submits the documented four-second sample with model `magi-2`, 1080p resolution and `async: true`:

```bash
python -m pip install magi-pro-cli
export ACEDATACLOUD_API_TOKEN='YOUR_API_KEY'
magi generate --prompt 'A blue paper boat bobs on gentle ripples in a sunlit pond. Static camera. Soft water sounds.' \
  --duration 4 --ratio 16:9 --audio > receipt.json
```

```json
{
  "task_id": "87ca118a-8e70-47d5-afc8-dd32bb22d7b0",
  "trace_id": "fac42a3a-492c-493e-a36b-5b5fe59d0544"
}
```

Query your submission's task ID:

```bash
TASK_ID=$(jq -er '.task_id' receipt.json)
magi task "$TASK_ID"
```

A pending record has no `response` yet. This excerpt shows the shape of a documented pending record from a separate run (your IDs come from `receipt.json`):

```json
{
  "id": "36307c58-8099-4827-a8ef-9851f7c63841",
  "trace_id": "dd0206d3-55d5-4378-a870-b77d2056c502",
  "created_at": 1797345723.8819134
}
```

Wait a few seconds and query **the same** `TASK_ID` until the final `response` appears; do not submit another video.

```bash
magi task "$TASK_ID"
```

```json
{
  "id": "87ca118a-8e70-47d5-afc8-dd32bb22d7b0",
  "trace_id": "fac42a3a-492c-493e-a36b-5b5fe59d0544",
  "response": {
    "success": true,
    "task_id": "87ca118a-8e70-47d5-afc8-dd32bb22d7b0",
    "trace_id": "fac42a3a-492c-493e-a36b-5b5fe59d0544",
    "data": {
      "model": "magi-2",
      "duration": 4,
      "resolution": "1080p",
      "ratio": "16:9",
      "video_url": "https://cdn.acedata.cloud/uploads/magi-2-8511623e626a.mp4"
    },
    "cost": {"list_amount": 3.52, "amount": 3.168, "currency": "credit"}
  }
}
```

Open or download `response.data.video_url`. The documented example above points to an archived copy of the sample. If `response.success` is `false`, inspect `response.error` instead.

## Credits and billing

When Credits reservations are enabled, MAGI video generation holds **6 Credits** at submission. The hold is not a cap on the final charge: the list price remains **0.88 Credits per billed second** (26.4 Credits for 30 seconds). Check `response.cost.amount` in the completed task for the actual charge. Task queries remain free.

## More options

- `magi wait "$TASK_ID"` polls the original task and prints the MP4 URL. If the wait times out, resume it using the same ID. Keep the receipt and trace ID rather than resubmitting after an ambiguous timeout.
- Use `--first-frame-url` and optionally `--last-frame-url` to control framing. Or repeat `--image-url`, `--video-url` and `--audio-url` to guide appearance, movement and sound. Use publicly readable HTTPS URLs; do not mix frame flags and reference arrays.
- Use `--callback-url` for an HTTPS webhook you control. For lookup by trace, use `magi task --trace-id "$TRACE_ID"`. `magi tasks "$TASK_ID" "$SECOND_ID"` retrieves records in input order.

See the [generation guide (English)](https://platform.acedata.cloud/documents/magi-videos-integration?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) and the [task guide (English)](https://platform.acedata.cloud/documents/magi-tasks-integration?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen).
