# 采诗·情报采集（caishi）· v1

> 情报采集：文本规范化、摘要去重、来源留痕。

铭文：陈诗观风，去芜存菁。

- 纯标准库实现，零第三方依赖。
- 行为测试：`python -m pytest caishi/tests -q` 或 `python -m unittest discover -s caishi/tests`。
- 自检：`python -m caishi`。


---

## 原占位页存档（保留原说明页）

### GitHub 原页

<!-- mcp-name: io.github.tanbopiao/caishi -->

[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/tanbopiao/caishi)

# 采诗 caishi —— 小红书公开笔记采集 MCP server

> 铭文：**古有采诗之官，王者所以观风俗，知得失**。出自《汉书·艺文志》。
> 古有采诗之官观民间风俗，今有采诗算子读公开笔记。

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
一个纯标准库、单文件、零第三方依赖的 MCP server：按关键词搜索小红书公开笔记、
读取笔记详情与评论，供智能体做内容研究、舆情观察与选题参考。

## 功能

三个工具：

- `search_notes`：按关键词搜索公开笔记（标题 / 作者 / 点赞 / 链接）；
- `get_note_content`：获取笔记详情（标题 / 正文 / 标签 / 作者 / 点赞）；
- `get_note_comments`：获取笔记评论（可能为空，视页面数据而定）。

实现方式：直接请求页面并解析内嵌初始数据（`window.__INITIAL_STATE__`），
纯标准库 `html.parser` 与正则完成解析，不依赖无头浏览器。

## 开始前准备（授权与密钥指引）

- **需要一份小红书网页版 cookie**（登录凭据，用于读取登录后可见的公开内容）：
  1. 用浏览器登录 [xiaohongshu.com](https://www.xiaohongshu.com)；
  2. 按 F12 打开开发者工具 → Network（网络）标签 → 刷新页面 → 点任意请求 → 复制请求头里 `cookie:` 后面的整串值；
  3. 配置为环境变量 `REDNOTE_COOKIE`，或存入一个文件并 `chmod 600` 后用 `--cookie-file` 指定；
- **没有 cookie 也能试**：部分公开内容可直接读取，但搜索大概率命中登录墙——建议配好 cookie 再用；
- **cookie 安全红线**：cookie 等同你的登录凭据，只留在本机环境变量或 600 文件里，**不要提交进 git、不要发给任何人（包括卖方）**；本算子只在运行时读取，不落盘、不上传；
- **环境要求**：Python 3（纯标准库，无需 pip 安装）；
- **验证跑通**：配好后跑一次 `search_notes`，能返回结果即就绪。

## 用法

```bash
# 通过环境变量提供 cookie（推荐）
REDNOTE_COOKIE='a=1; b=2' python3 caishi.py

# 或通过 600 权限的 cookie 文件
python3 caishi.py --cookie-file /path/to/cookies.txt
```

### MCP 客户端配置示例

```json
{
  "mcpServers": {
    "caishi": {
      "command": "python3",
      "args": ["/path/to/caishi.py"],
      "env": { "REDNOTE_COOKIE": "你的浏览器 cookie" }
    }
  }
}
```

## 与上游的取舍

上游 [iFurySt/RedNote-MCP](https://github.com/iFurySt/RedNote-MCP)（MIT）为 TypeScript 约 1027 行，
依赖 Playwright 无头浏览器渲染页面后按 DOM 选择器抓取。本算子的取舍：

| 维度 | 上游 | 本算子 |
| --- | --- | --- |
| 规模 | TypeScript 约 1027 行 | 单文件约 230 行 |
| 依赖 | Playwright（含浏览器内核） | 零依赖，纯标准库 |
| 抓取方式 | 无头浏览器渲染 + DOM 选择器 | 直接解析页面内嵌初始数据 |
| cookie 存储 | 明文写 cookies.json（issue #36） | 环境变量或 600 权限文件 |
| 登录 | 扫码登录工具 | 砍掉；cookie 由用户自备 |
| 工具 | 搜索 / 详情 / 评论 / 登录 | 保留核心三工具 |

修复上游 issue [#36](https://github.com/iFurySt/RedNote-MCP/issues/36)：
cookie 不再明文落盘，从环境变量 `REDNOTE_COOKIE` 或 600 权限文件读取。

## 边界（如实声明）

- 小红书为 JS 重度站点，本算子依赖页面内嵌初始数据，**平台改版即可能失效**；
- 未配置有效 cookie 时搜索会命中登录墙，只能拿到部分公开内容；
- 评论数据视页面返回而定，可能为空；
- 本算子仅采集公开内容，遵守目标站点条款，不做登录态批量抓取；
- 请合理控制请求频率，尊重目标站点。

## 致谢与理念

- 上游项目：[iFurySt/RedNote-MCP](https://github.com/iFurySt/RedNote-MCP)（MIT License），感谢其开源探索；
- 本算子为**独立重写、无代码血缘**：未复制上游任何代码，仅借鉴其公开文档中的功能语义与已知问题；
- 复刻哲学：轻量化——单文件、零依赖、纯标准库，把一个功能做对、做小、可审计；
- 铭文出处：《汉书·艺文志》。

## License

MIT © tanbopiao


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is caishi?**
采诗 caishi —— 小红书公开笔记采集 MCP server (caishi) — 一个纯标准库、单文件、零第三方依赖的 MCP server：按关键词搜索小红书公开笔记、 读取笔记详情与评论，供智能体做内容研究、舆情观察与选题参考。. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.

<!-- ECOSYSTEM:START -->
---
**生态导航**：本作品属于 [元枢工具货架](https://github.com/tanbopiao)（32 件 MCP，自动聚合）。
同门：[tanze](https://github.com/tanbopiao/tanze)（深研） · [pialuo](https://github.com/tanbopiao/pialuo)（网页提取） · [wengu](https://github.com/tanbopiao/wengu)（跨会话记忆） · [jiwei](https://github.com/tanbopiao/jiwei)（像素特效） · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime)（约束治理） · [agent-eval-engine](https://github.com/tanbopiao/agent-eval-engine)（可验证评测） · [全部作品](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->

## Agent 一键接入

```bash
python3 caishi.py --cookie-file /path/to/cookies.txt
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)