# Research OS MCP

Connect a research assistant to a team workspace. Use the hosted Streamable HTTP service directly or run this package as a local stdio adapter. Includes a reusable Python tool registry and typed schemas. The team web app, database and identity provider are separately hosted.

## Connect

Ask the project owner for an invitation. Open the invitation, create your account, then click your name in the top right and generate a personal key. One connection follows your current and future project memberships. Choose read-only to cap access across all projects. Older project-specific keys stay scoped to their original project.

### Streamable HTTP

Copy the exact HTTPS MCP endpoint from the project, including the trailing slash. Use the client's secret store for the bearer key. Example Codex configuration in `~/.codex/config.toml`:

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
4. 有编辑权限时，可以说「把我们刚才讨论的假设保存为待验证记录，回读确认」。一个连接可访问已加入的所有项目。管理员调整项目权限后立即生效，每次写入限一个项目。

## Tools

| Tool | Purpose |
| --- | --- |
| list_projects | List accessible projects and their effective roles |
| get_context | Read its state and changes since a cursor |
| get_events | Page through updates in order |
| get_record | Fetch evidence and revisions |
| get_stage | Fetch a stage and linked records |
| search_records | Filter by query, kind and status |
| commit_changes | Save hypotheses, decisions, stages and narrative patches |

An editable key can revise its own hypotheses and decisions. Experiment records and findings are read-only through this interface. Stage and narrative edits use the current shared project version or stage version.

For pagination save `next_sequence` separately per project and client after processing each page. Follow `has_more`. Create new request IDs for new writes. Retry identical payloads with the original ID. Supply `expected_version` for updates. Re-read after a conflict and reconcile both edits.

Example arguments for `commit_changes` in a **test** project:

```json
{"request":{"request_id":"example-request-01","changes":[{"op":"record.create","project_id":"demo","id":"example-01","data":{"kind":"hypothesis","title":"Transfer test","claim":"Feedback improves the next task","status":"proposed"}}]}}
```

## Build a compatible host

Import `build_server(dispatch, origin)` from `research_os_mcp`. Supply an async callback accepting a tool name, argument dictionary and FastMCP context. It returns a dictionary. Mount `server.streamable_http_app()` under `/mcp` and run `server.session_manager.run()` in the application lifespan. Authenticate requests before entering the MCP application. Resolve project access from authenticated identity, enforce it for every read and write including nested references, and store request IDs per actor. The tool registry does not implement storage or access control.

MIT licensed. See [LICENSE](LICENSE).
