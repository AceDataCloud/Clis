# Tripo CLI by Ace Data Cloud

Generate 3D models from text or reference views, import or convert models, and rig or retarget models for animation.

## Quickstart

### 1. Save your General application API key

1. Sign in at [Applications](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen).
2. Open **General application**, choosing **Initialize General Application** if needed.
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Use the raw value in `ACEDATACLOUD_API_TOKEN`, without `Bearer `.

![Earlier console layout with the application key controls](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) and [current pricing](https://platform.acedata.cloud/models?utm_source=github&utm_medium=referral&utm_campaign=evergreen).

### 2. Submit one model generation

Install the CLI with `pip install tripo-cli`. The CLI submits asynchronously by default. The JSON below and in the next step shows excerpts from the [generation](https://platform.acedata.cloud/documents/tripo-generations-integration?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) and [task lookup](https://platform.acedata.cloud/documents/tripo-tasks-integration?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) guides; use the ID returned by your request.

```bash
export ACEDATACLOUD_API_TOKEN="YOUR_API_KEY"
tripo generate --json '{"model":"v3.1-20260211","prompt":"A simple robot with arms outstretched"}'
```
```json
{
  "task_id": "00000000-0000-4000-8000-000000000001"
}
```

### 3. Query the original task to completion

```bash
TASK_ID="00000000-0000-4000-8000-000000000001"
tripo tasks "$TASK_ID"
```
```json
{
  "id": "00000000-0000-4000-8000-000000000001",
  "type": "generations",
  "progress": 25
}
```

Wait a few seconds, then query the same task again until `finished_at` is set.

```bash
tripo tasks "$TASK_ID"
```
```json
{
  "id": "00000000-0000-4000-8000-000000000001",
  "type": "generations",
  "progress": 100,
  "finished_at": 1790000021,
  "response": {
    "success": true,
    "data": [
      {
        "id": "00000000-0000-4000-8000-000000000002",
        "model_url": "https://cdn.acedata2.cloud/tripo/b0c52df3-d13c-416d-881c-b088dd1d238c-model.glb",
        "format": "GLB"
      }
    ]
  }
}
```

Download the GLB from `response.data[0].model_url` when `response.success` is `true`, and save `response.data[0].id` for later operations. On failure, inspect `response.error`. If submission times out or its outcome is unclear, look up the original task rather than submitting again.

## More examples

```bash
tripo models convert --json '{"model_id":"MODEL_ID","format":"FBX"}'
tripo animations rig_check --json '{"model_id":"MODEL_ID"}'
tripo tasks --batch FIRST_TASK_ID SECOND_TASK_ID
```

For rig checks read `response.data[0].riggable`. Use `--trace` to look up trace IDs. JSON input accepts the operation options from the API contract, including image URLs, texture quality, conversion settings, and animation presets. Paid operations use the application's Ace Credits. Import, rig check, and task lookup are free.
