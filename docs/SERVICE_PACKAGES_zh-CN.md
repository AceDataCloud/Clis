# 按服务名找到正确安装包

[English](SERVICE_PACKAGES.md)

下表列出 Ace Data Cloud 维护的服务 CLI 和 MCP。发布状态核验于 2026-12-08。

| 服务 | CLI 安装入口 | MCP 包 | 本地检查 |
|---|---|---|---|
| ACE Music | [acemusic-cli](https://pypi.org/project/acemusic-cli/) | [mcp-acemusic](https://pypi.org/project/mcp-acemusic/) | `acemusic models` |
| Face Transform | [源码安装](https://github.com/AceDataCloud/Clis/tree/main/face-change) | [mcp-face-transform](https://pypi.org/project/mcp-face-transform/) | `face-change analyze --help` |
| Fish Audio | [fish-cli](https://pypi.org/project/fish-cli/) | [mcp-fish](https://pypi.org/project/mcp-fish/) | `fish-cli tts-models` |
| Flux | [flux-pro-cli](https://pypi.org/project/flux-pro-cli/) | [mcp-flux-pro](https://pypi.org/project/mcp-flux-pro/) | `flux --help` |
| Google Search | [serp-cli](https://pypi.org/project/serp-cli/) | [mcp-serp](https://pypi.org/project/mcp-serp/) | `serp search --help` |
| GPT Image | [openai-pro-cli](https://pypi.org/project/openai-pro-cli/) | [mcp-openai-pro](https://pypi.org/project/mcp-openai-pro/) | `openai-cli image --help` |
| Grok Video | [源码安装](https://github.com/AceDataCloud/Clis/tree/main/grok) | [mcp-grok](https://pypi.org/project/mcp-grok/) | `grok video --help` |
| HappyHorse | [happyhorse-cli](https://pypi.org/project/happyhorse-cli/) | [mcp-happyhorse](https://pypi.org/project/mcp-happyhorse/) | `happyhorse models` |
| Kling | [kling-pro-cli](https://pypi.org/project/kling-pro-cli/) | [mcp-kling](https://pypi.org/project/mcp-kling/) | `kling --help` |
| Midjourney | [midjourney-pro-cli](https://pypi.org/project/midjourney-pro-cli/) | [mcp-midjourney](https://pypi.org/project/mcp-midjourney/) | `midjourney --help` |
| MiniMax | [源码安装](https://github.com/AceDataCloud/Clis/tree/main/minimax) | [mcp-minimax](https://pypi.org/project/mcp-minimax/) | `minimax --help` |
| Nano Banana | [nano-banana-pro-cli](https://pypi.org/project/nano-banana-pro-cli/) | [mcp-nanobanana-pro](https://pypi.org/project/mcp-nanobanana-pro/) | `nano-banana-pro models` |
| Qwen Image | [qwen-image-cli](https://pypi.org/project/qwen-image-cli/) | [mcp-qwen-image](https://pypi.org/project/mcp-qwen-image/) | `qwen-image --help` |
| Seedance | [seedance-cli](https://pypi.org/project/seedance-cli/) | [mcp-seedance](https://pypi.org/project/mcp-seedance/) | `seedance models` |
| Seedream | [seedream-cli](https://pypi.org/project/seedream-cli/) | [mcp-seedream-pro](https://pypi.org/project/mcp-seedream-pro/) | `seedream --help` |
| Suno | [suno-cli](https://pypi.org/project/suno-cli/) | [mcp-suno](https://pypi.org/project/mcp-suno/) | `suno models` |
| Tripo | [tripo-cli](https://pypi.org/project/tripo-cli/) | [mcp-tripo](https://pypi.org/project/mcp-tripo/) | `tripo --help` |
| Veo | [veo-cli](https://pypi.org/project/veo-cli/) | [mcp-veo](https://pypi.org/project/mcp-veo/) | `veo --help` |
| Wan | [wan-cli](https://pypi.org/project/wan-cli/) | [mcp-wan](https://pypi.org/project/mcp-wan/) | `wan --help` |

运行 `adc packages` 查看已安装版本的离线目录，或用 `adc packages "Google Search"` 查询单个服务。源码安装行链接到对应的仓库目录，README 提供安装命令。

## 1. 安装具体服务

先点包页面，核对源码归属 AceDataCloud，在隔离 Python 环境安装。例如：

```bash
python -m pip install suno-cli
suno --help
suno models
```

HappyHorse CLI 已正式公开：[happyhorse-cli 2026.10.19.4](https://pypi.org/project/happyhorse-cli/2026.10.19.4/) 于2026-10-20上海时间发布，使用现有publisher正常流程。官方wheel/sdist哈希、精确源码README和新环境安装/本地help/models已验证；版本日期按UTC。现在可 `python -m pip install happyhorse-cli`，但这不代表真实视频生成或账单已验。独立HappyHorse MCP仍可按需安装。GPT Image CLI 使用现有 `openai-pro-cli`。MCP 已有独立品牌工具入口：官方 Registry 名称 `io.github.AceDataCloud/mcp-gpt-image`，复用 **mcp-openai-pro>=2026.10.18.2** 并保留 **--profile gpt-image**，只展示五个图像/任务工具；这不是新PyPI包。不要用泛OpenAI托管地址代替它，也不要把第三方PyPI同名 `mcp-gpt-image` 当Ace包。按[完整GPT Image指南](https://github.com/AceDataCloud/OpenAIMCP/blob/main/GPT_IMAGE.md)配置：

```bash
uvx --from 'mcp-openai-pro>=2026.10.18.2' mcp-openai-pro --profile gpt-image
```

把本机自己的应用Key放入宿主该server的 `ACEDATACLOUD_API_TOKEN`，先用免费静态 `gpt_image_list_models`，不发生成。独立Registry收录不代表所有下游客户端GUI安装已验。MCP 包可能共用顶层 Python 模块，请使用宿主的独立 `uvx` 环境，不要把多个包直接混装到同一环境运行。

## 2. 注册/登录并取得正确的 API Key

1. 打开 [Ace Data Cloud → Applications / 我的应用](https://platform.acedata.cloud/console/applications?utm_source=opensource&utm_medium=referral&utm_campaign=evergreen)，注册或登录；没有通用应用时点击 **Initialize General Application / 初始化通用应用**。
2. 使用签发时保存的原始 Key。受保护的 Key 仅显示一次，掩码无法用于调用。需要新 Key 时，进入 **Manage Keys / 管理密钥 → Create / 创建**，给本次集成命名。检查服务和模型权限、有效期、用量限制及余额，再核对[当前价格](https://platform.acedata.cloud/models?utm_source=opensource&utm_medium=referral&utm_campaign=evergreen)。
3. 如果启用 **Allowed APIs / 允许的接口**，同时允许该服务所需生成和任务查询接口；查询权限不等于生成权限。不要用平台管理 Token 或 Discord 代理凭据代替生成 Key。

![Copy an application API key](https://raw.githubusercontent.com/AceDataCloud/SunoDify/8d3d03570e73324220f111f7fe343da0792a8071/_assets/tutorial/get-api-key-en.png)

原图来自 Suno Dify 教程固定提交 `8d3d0357`，真实敏感值已遮挡；仅展示通用密钥步骤，不证明 CLI 安装或新调用。

## 3. 配置当前终端，再使用服务

只复制原始 Token，不加 Bearer、引号或空格。在启动 CLI 的环境设置 `ACEDATACLOUD_API_TOKEN`；MCP 则填到宿主该服务器的凭据/环境变量位置。不要放提示词、Git 或截图；使用自己 shell 的安全输入方式。查看 --help 和静态参考列表不需要 Key。

确认权限、余额和当前价后才提交生成。保存返回的 task ID，按服务 README 的 task/wait 命令查询**同一个 ID**到最终状态；pending 不能靠重复生成解决。进程退出成功、运行中的预览均不代表最终媒体，完成后打开返回链接，再独立核对使用账单。

| 问题 | 操作 |
|---|---|
| 401/403 | 检查完整原始 Key、有效期及应用/服务权限。若 Key 设置了[接口或来源 IP 限制](https://platform.acedata.cloud/documents/platform-credential-create)，请确认生成与任务查询均符合限制。不要把 Key 发给支持。 |
| 400 | 核对该服务当前README的准确命令、模型和参数，不混用不同服务字段。 |
| pending或无结果URL | 查询原task ID，不重新生成来轮询。 |
| 429 `too_many_requests` | 降低请求频率并等待。试用账号仍受接口限流约束，但不再有单请求并发限制。不要自动重试计费请求。 |
| 5xx/超时 | 先查原任务/trace，再决定是否重新发起收费操作。 |

## 给集成维护者

复用 service-packages.json 的服务名到真实Ace包映射，修改单一源码再镜像，不据别名臆造独立包或搜索排名。官方[PyPA元数据规范](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)说明summary/keywords/author/source字段；修改后需发布新版本再读包页。搜索截图和真实首调独立留日期回执。
