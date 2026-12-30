# ACE Music CLI

Create songs from an idea or custom lyrics, write lyrics, and retrieve the original task through Ace Data Cloud.

<!-- canonical-documentation -->
[Documentation](https://platform.acedata.cloud/documents/acemusic?utm_source=github&utm_medium=referral&utm_campaign=evergreen)

This new package is prepared for release alongside the ACE Music API. Verify package/API publication before use. Source development: `pip install -e ".[dev,test]"`.

## Quickstart

### 1. Save your General application API key

1. Sign in or register at [Applications](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen).
2. Open **General application**, choosing **Initialize General Application** if needed.
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Save the raw value in `ACEDATACLOUD_API_TOKEN`; do not include `Bearer ` or use a `platform-...` account-management token.

![Earlier console layout with the application key controls](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) and [current ACE Music pricing](https://platform.acedata.cloud/services/acemusic?tab=pricing&utm_source=github&utm_medium=referral&utm_campaign=evergreen). Never share or commit your key.

### 2. Submit one song task

The [song guide (English)](https://platform.acedata.cloud/documents/acemusic-audios-integration?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) documents this prompt: a warm, hopeful Chinese folk song about taking the last bus home. The CLI sends `action=generate`, `model=acemusic-v1.1`, `custom=false`, the supplied `prompt` and `async=true`.

```bash
export ACEDATACLOUD_API_TOKEN="YOUR_API_KEY"
acemusic generate "一首关于坐末班车回家的中文民谣，木吉他伴奏，温暖而充满希望" --model acemusic-v1.1 --json
```

Documented submission response (HTTP 202; your task and trace IDs will differ):

```json
{
  "task_id": "ae17781e-b4cd-4ad9-869a-34b8cf96b057",
  "trace_id": "3102971e-7f6a-473c-8255-ba1e8eace89e",
  "status": "created"
}
```

Save your returned `task_id`. Acceptance is not song delivery; do not run generation again while waiting.

### 3. Query the same task to completion

Set `TASK_ID` to your submission's ID, not an audio ID. The value below belongs to the documented example. Task queries are authenticated and free, including with a zero balance.

```bash
TASK_ID="ae17781e-b4cd-4ad9-869a-34b8cf96b057"
acemusic task "$TASK_ID" --json
```

Pending query excerpt from Backend's validated task fixture (identifiers and partial track fields omitted; this is a contract example, not a recorded live response):

```json
{
  "type": "audios",
  "state": "processing",
  "status": "processing",
  "response": {
    "success": false,
    "status": "processing"
  }
}
```

Wait several seconds and repeat the query for **that same ID** while the task is processing. `state` determines whether to stop; a pending `response.success=false` is not a terminal failure.

```bash
acemusic task "$TASK_ID" --json
```

Documented completed query excerpt for the original task:

```json
{
  "id": "ae17781e-b4cd-4ad9-869a-34b8cf96b057",
  "type": "audios",
  "state": "succeeded",
  "response": {
    "success": true,
    "status": "succeeded",
    "data": [
      {
        "id": "3966103b-b0e3-4799-aa6d-b90dfc3e30ee",
        "model": "acemusic-v1.1",
        "title": "末班车的温热",
        "state": "succeeded",
        "duration": 182,
        "audio_url": "https://cdn.acedata2.cloud/acemusic/ae17781e-b4cd-4ad9-869a-34b8cf96b057-3966103b-b0e3-4799-aa6d-b90dfc3e30ee.mp3"
      },
      {
        "id": "51b08e57-a990-4aaf-9418-fe3750a833f1",
        "model": "acemusic-v1.1",
        "title": "末班车的温热",
        "state": "succeeded",
        "duration": 174,
        "audio_url": "https://cdn.acedata2.cloud/acemusic/ae17781e-b4cd-4ad9-869a-34b8cf96b057-51b08e57-a990-4aaf-9418-fe3750a833f1.mp3"
      }
    ]
  }
}
```

Open or save `response.data[].audio_url` to listen to the delivered MP3 candidates. Stop querying on terminal failure and inspect `response.error`; preserve delivered tracks on partial failure. If you see `submission_unknown`, stop automatic polling, keep the task and trace IDs, and contact support without resubmitting. See the [task guide (English)](https://platform.acedata.cloud/documents/acemusic-tasks-integration?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) for all states and result fields.

## More examples

If the console's **API Service Address** for ACE Music differs from the default, set `ACEDATACLOUD_API_BASE_URL` to that trusted Ace Data Cloud HTTPS base URL (without `/acemusic/audios` or `/acemusic/tasks`). Use the same setting for submission and task queries.

For custom generation, cover, and mashup, `--style` accepts up to 1000 Unicode code points after trimming whitespace. This limit does not apply to `acemusic lyrics`.

For audio and asset submissions, `--callback-url` accepts an HTTPS endpoint you control. Deduplicate callback deliveries by `(task_id, status)` so an earlier `submission_unknown` notice does not hide a later final result. Inspect `error.code` and `error.message` in direct responses or callbacks, and `response.error` in task queries. For HTTP 413 or 415, check the size limit and actual media format before trying different input.

```bash
acemusic models
acemusic generate "A warm folk song about returning home"
acemusic generate --lyric-file lyrics.txt --style "warm acoustic folk" --title "Home"
acemusic lyrics "A song about returning home" --style "folk"
acemusic upload https://example.com/owned-audio.mp3 --name "My reference" --audio-id OWNED_ANCHOR_AUDIO_ID
acemusic cover OWNED_AUDIO_ID --lyric-file lyrics.txt --style "warm acoustic folk"
acemusic mashup OWNED_AUDIO_A OWNED_AUDIO_B --lyric-file lyrics.txt --style "warm acoustic folk" --audio-influence 60
acemusic task ORIGINAL_TASK_ID
acemusic wait ORIGINAL_TASK_ID --interval 10 --timeout 600
acemusic download ORIGINAL_TASK_ID --output ./songs
acemusic history --page 1 --page-size 20
acemusic assets upload https://example.com/melody.mid --type midi
acemusic assets get PLATFORM_ASSET_ID
acemusic assets list --type midi --page 1 --page-size 20
acemusic generate "Acoustic folk using this melody" --asset-id PLATFORM_ASSET_ID --asset-type midi
```

Save the task ID immediately. `wait` polls the original task and exits nonzero on failure, partial failure, or `submission_unknown` while preserving the JSON result. After a wait timeout, resume with the original ID. If submission times out without an ID, check `acemusic history` or contact support before submitting again. For lyrics, a separate paid request, use the task API if the response is HTTP 202. Check [current pricing](https://platform.acedata.cloud/services/024e09b4-52cf-5e98-a91a-efedf43104c4?utm_source=github&utm_medium=referral&utm_campaign=evergreen) for the applicable package.

Models: `acemusic-v1.1` (default), `acemusic-v1`. Generation, cover and mashup target two MP3 candidates. Upload is a separate priced operation importing one track; it never creates a cover implicitly. Cover and mashup require `acemusic-v1.1` (selected automatically), lyrics/style and caller-owned compatible platform audio IDs returned by successful tasks, not task IDs. Mashup takes two or three distinct references. Use `--style-influence` (integer 1–100, default 80) for v1.1 custom generation, cover and mashup. `--audio-influence` is 1–100 (default 60); title is optional for reference actions. An upload may use `--audio-id` to anchor it to an existing owned source for later reference use. Wait for the upload to succeed before using its returned audio ID. The service validates source ownership and compatibility; do not change references or upload again automatically on rejection. Final failed/partial generation groups and failed imports are free under current service rules. Continuation, voices, stems, WAV, MIDI and video export remain unsupported.

`download` accepts final Ace Data Cloud CDN audio URLs and preserves existing files. Tests mock HTTP and do not spend account credit. Run `ruff check .`, `ruff format --check .`, `pytest` and `python -m build`.

Asset imports use the assets API permission and are priced separately. After a successful import, use the asset ID and type from the original task’s `response.data`. Asset details and history are free. MIDI, image and video references are for `acemusic-v1.1` idea generation. For an image, import a PNG, JPEG or WebP (up to 32 MiB), then query that import to completion before using its asset ID:

```bash
acemusic assets upload https://example.com/owned-artwork.webp --type image
acemusic wait "$IMPORT_TASK_ID"
acemusic generate "Write a warm folk song inspired by this image" --model acemusic-v1.1 \
  --asset-id "$IMAGE_ASSET_ID" --asset-type image
```

Use the returned import `task_id` as `IMPORT_TASK_ID` and `response.data.id` as `IMAGE_ASSET_ID`. Reuse the asset ID for future songs without importing it again. See the [asset guide (English)](https://platform.acedata.cloud/documents/acemusic-assets-integration?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen).
