# Research OS MCP

Connect a research assistant to a team workspace. Use the hosted Streamable HTTP service directly or run this package as a local stdio adapter. Includes a reusable Python tool registry and typed schemas. The team web app, database and identity provider are separately hosted.

## Connect

Ask your workspace administrator for an invitation. Open the invitation, create your account, then click your name in the top right and generate a personal key. One connection follows your current and future project memberships. Choose read-only to cap access across all projects. Older project-specific keys stay scoped to their original project.

### Streamable HTTP

Copy the exact HTTPS MCP endpoint from your account settings, including the trailing slash. Use the client's secret store for the bearer key. Example Codex configuration in `~/.codex/config.toml`:

```toml
[mcp_servers.research_team]
url = "https://research.example.org/mcp/"
bearer_token_env_var = "RESEARCH_OS_TOKEN"
```

Set the named variable in the environment of the client. Each member uses their own key. Clients that require interactive OAuth need a separate OAuth integration.

### stdio

Install from a checkout with Python 3.11+ and `python -m pip install .`. Set `RESEARCH_OS_MCP_URL` and `RESEARCH_OS_TOKEN` in your client environment. Launch `research-os-mcp` as a stdio server. Supply the real endpoint and key through client settings, never through a model prompt or CLI argument.

### 中文快速上手

1. 接受项目邀请，登录团队版。点击右上角用户名，生成个人密钥。可选择「跟随项目权限」或「全部只读」。
2. 支持远程 MCP 的工具直接填写 HTTPS 地址，认证选择 Bearer。支持本机 stdio 的工具也可以安装此包，配置上述两个环境变量。
3. 在 AI 对话里说「用 Research OS 列出我能访问的项目，读取当前重点和下一步」。
4. 选择「跟随项目权限」后，即使尚未加入项目，也可以说「把这次讨论建为我的个人项目，写入研究问题、假设和第一阶段，再回读确认」。新项目默认仅本人可见。共享由项目负责人在网页管理。
5. 对有编辑权限的项目，可以说「根据已有日志更新实验状态、指标和结果来源，补充研究发现，回读确认」。同一个连接可以讨论和记录实验。「全部只读」连接只能查询。
6. 直接使用远程 MCP 的客户端重新加载工具列表即可。使用本地 stdio 适配器的用户需将适配器更新至 0.3.0 或更高版本。

## 图表与附件

先用 `get_stage` 或 `get_record` 确认目标、正文和版本。以下示例把流程图附到已有阶段。替换示例 ID 后，用 `upload_attachment` 传入这些参数。

```text
{
  "project_id": "example",
  "target_type": "stage",
  "target_id": "stage-1",
  "filename": "流程.svg",
  "request_id": "example-flow-1",
  "expected_version": 0,
  "expected_target_version": 1,
  "content": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 420 80'><text x='16' y='46' font-size='22'>提出问题 → 采集证据 → 修订假设</text></svg>"
}
```

- 上传后即可在详情看到文件。要指定插图位置，使用 `commit_changes` 更新阶段的 `summary` 或记录的 `body`，在相应位置写入 `[[file:流程.svg@1]]`。更新时保留其他字段。阶段中用 `[[record:exp-1]]` 引用已列入 `linked_record_ids` 的记录。
- 实验使用 `target_type="record"` 和实验记录 ID。传 UTF-8 文本 `content` 或原件的 `content_base64`，二选一。SVG 最大 512 KiB，仅静态形状、文字和展示属性，禁用脚本、样式表、外部资源。Markdown 最大 1 MiB，CSV 最大 4 MiB、512 列，PDF 最大 8 MiB。
- `list_attachments` 只需前三个参数。`get_attachment` 再提供 `filename` 和可选的 `version`。按顺序解码各段的 `content_base64`，后续请求固定第一段返回的版本，传 `offset=next_offset`，直到 `next_offset` 为 null。每段默认 49152 字节，最大 262144 字节。完整内容可用返回的 `sha256` 核对。
- 新文件用 `expected_version=0`，更新同名文件传当前文件版本。内容相同不增加版本。重试同一请求复用 `request_id`。可选的 `expected_target_version` 校验阶段或记录的版本。上传只改变附件版本。附件继承项目权限，查看者可读，编辑者可上传。

## Tools

| Tool | Purpose |
| --- | --- |
| list_projects | List accessible projects, effective roles and `can_create_project` |
| get_context | Read its state and changes since a cursor |
| get_events | Page through updates in order |
| get_record | Fetch evidence and revisions |
| get_stage | Fetch a stage and linked records |
| search_records | Filter by query, kind and status |
| commit_changes | Create private projects and maintain research, experiment and progress records |
| upload_attachment | Attach or version a file on a stage or record with edit access |
| list_attachments | List file metadata, versions and SHA-256 digests |
| get_attachment | Read the original bytes for a file version |

An account key following project permissions can create a private project even if the account has no projects. A read-only key or a key scoped to a single project cannot create projects. Existing projects require edit access for writes. Only the originating connection can revise its hypotheses and decisions. Project sharing and invitations are managed on the website.

Use `project.create` first in a new project batch. Any further operations in this batch must create records or stages in the new project. On existing projects, use `project.research.update` to patch research questions and plans. Use `project.execution.update` to patch execution fields and the findings summary. Both patches use the project's version and preserve omitted fields. Record and stage updates replace their complete data. Reporting progress does not launch jobs.

For pagination save `next_sequence` separately per project and client after processing each page. Follow `has_more`. Create new request IDs for new writes. Retry identical payloads with the original ID. Supply `expected_version` for updates. Re-read after a conflict and reconcile both edits.

Example arguments for `commit_changes` in a **test** project:

```json
{"request":{"request_id":"example-request-01","changes":[{"op":"record.create","project_id":"demo","id":"example-01","data":{"kind":"hypothesis","title":"Transfer test","claim":"Feedback improves the next task","status":"proposed"}}]}}
```

### Create a personal project

```json
{"request":{"request_id":"demo-create-01","changes":[{"op":"project.create","id":"demo","data":{"name":"Retrieval study","research_state":{"question":"Does evidence position affect accuracy?"}}},{"op":"stage.create","id":"demo-stage","project_id":"demo","data":{"title":"Baseline"}}]}}
```

### Report a completed experiment

This example uses fictional data. Supply the actual run references, measurements and current project version.

```json
{"request":{"request_id":"demo-report-01","changes":[{"op":"record.create","id":"demo-run","project_id":"demo","data":{"kind":"experiment","title":"Baseline","status":"completed","run_id":"baseline-01","config_ref":"baseline.yaml","code_ref":"example-revision","result_ref":"scores.json","metrics":{"accuracy":0.75}}},{"op":"record.create","id":"demo-finding","project_id":"demo","data":{"kind":"finding","title":"Baseline score","claim":"Accuracy was 0.75","status":"supported","evidence":[{"record_id":"demo-run","version":1,"relation":"supports"}]}},{"op":"project.execution.update","id":"demo","expected_version":1,"data":{"summary":"Baseline completed","active_experiment_ids":[],"findings":"Baseline accuracy was 0.75"}}]}}
```

## Build a compatible host

Import `build_server(dispatch, origin)` from `research_os_mcp`. Supply an async callback accepting a tool name, argument dictionary and FastMCP context. It returns a dictionary. Mount `server.streamable_http_app()` under `/mcp` and run `server.session_manager.run()` in the application lifespan. Authenticate requests before entering the MCP application. Resolve project access from authenticated identity, enforce it for every read and write including nested references, and store request IDs per actor. On creation derive ownership from the authenticated account, reject existing IDs and limit the batch to the new project. Disallow creation for project-scoped or read-only keys. The tool registry does not implement storage or access control.

MIT licensed. See [LICENSE](LICENSE).
