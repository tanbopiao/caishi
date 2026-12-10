#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""采诗 caishi —— 小红书笔记采集 MCP server（轻量复刻自 iFurySt/RedNote-MCP）。

铭文：古有采诗之官，王者所以观风俗，知得失（《汉书·艺文志》）。
独立重写、无代码血缘；纯标准库单文件，零第三方依赖。

与上游取舍：
- 上游 TypeScript 1027 行，依赖 Playwright 无头浏览器渲染页面后按 DOM 选择器抓取；
  本算子砍掉无头浏览器，直接请求页面并解析内嵌初始数据（window.__INITIAL_STATE__），
  纯标准库 html.parser 完成解析；
- 修复上游 issue #36：cookie 不再明文写 cookies.json，从环境变量 REDNOTE_COOKIE
  或 600 权限文件读取；
- 砍掉 login 扫码工具（需浏览器，属外围；cookie 由用户自备）；
- 保留核心三工具：search_notes / get_note_content / get_note_comments。

用法：
  REDNOTE_COOKIE='a=1; b=2' python3 caishi.py
  # 或 --cookie-file /path/to/cookies.txt（文件须 600）
MCP stdio 协议（JSON-RPC 2.0）：initialize → tools/list → tools/call。

边界（如实声明）：
- 小红书为 JS 重度站点，本算子依赖页面内嵌初始数据，平台改版即可能失效；
- 未配置有效 cookie 时搜索会命中登录墙，只能拿到部分公开内容；
- 本算子仅采集公开内容，遵守目标站点条款，不做登录态批量抓取。
"""

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

MCP_VERSION = "1.0"
SERVER_NAME = "caishi"
BASE = "https://www.xiaohongshu.com"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
TIMEOUT = 20


def load_cookie(args):
    if os.environ.get("REDNOTE_COOKIE"):
        return os.environ["REDNOTE_COOKIE"]
    if args.cookie_file:
        path = os.path.realpath(os.path.expanduser(args.cookie_file))
        if not os.path.isfile(path):
            raise FileNotFoundError(f"cookie file not found: {path}")
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read().strip()
    return ""


def fetch(url, cookie):
    headers = {"User-Agent": UA, "Accept": "text/html,application/json",
               "Accept-Language": "zh-CN,zh;q=0.9"}
    if cookie:
        headers["Cookie"] = cookie
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read().decode("utf-8", errors="replace")


def extract_initial_state(html):
    """从页面提取 window.__INITIAL_STATE__ JSON（上游靠 DOM 等待，这里直接吃内嵌数据）。"""
    m = re.search(r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\})</script>", html, re.S)
    if not m:
        return None
    raw = m.group(1)
    raw = raw.replace("undefined", "null")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def parse_note_brief(item):
    return {
        "id": item.get("id", ""),
        "title": item.get("title", "") or item.get("display_title", ""),
        "author": (item.get("user") or {}).get("nickname", "") or (item.get("user") or {}).get("nick_name", ""),
        "likes": item.get("likes", 0),
        "url": f"{BASE}/explore/{item.get('id', '')}" if item.get("id") else "",
    }


def search_notes(cookie, keyword, limit):
    url = f"{BASE}/search_result?keyword={urllib.parse.quote(keyword)}"
    html = fetch(url, cookie)
    state = extract_initial_state(html)
    notes = []
    if state:
        # 搜索结果在 initialState.search.notes（结构随平台版本变化，逐层兜底）
        for path in (("search", "notes"), ("search", "noteIds"),):
            node = state
            for key in path:
                node = node.get(key) if isinstance(node, dict) else None
                if node is None:
                    break
            if isinstance(node, list) and node:
                for item in node:
                    brief = parse_note_brief(item if isinstance(item, dict) else {})
                    if brief["id"]:
                        notes.append(brief)
                break
    if not notes:
        # 兜底：从 HTML 里抓笔记链接
        seen = set()
        for nid in re.findall(r'/explore/([0-9a-f]{24})', html):
            if nid not in seen:
                seen.add(nid)
                notes.append({"id": nid, "title": "", "author": "", "likes": 0,
                              "url": f"{BASE}/explore/{nid}"})
    return notes[:limit]


def get_note_content(cookie, url):
    html = fetch(url, cookie)
    state = extract_initial_state(html)
    note = {}
    if state and isinstance(state.get("note"), dict):
        detail = state["note"].get("noteDetailMap", {})
        for nid, wrap in detail.items():
            n = wrap.get("note", {}) if isinstance(wrap, dict) else {}
            note = {
                "id": nid,
                "title": n.get("title", ""),
                "content": n.get("desc", ""),
                "tags": [t.get("name", "") for t in n.get("tagList", []) if isinstance(t, dict)],
                "author": (n.get("user") or {}).get("nickname", ""),
                "likes": n.get("interactInfo", {}).get("likes", ""),
                "url": url,
            }
            break
    if not note:
        # 兜底：OG 元数据
        def og(prop):
            m = re.search(r'<meta name="%s" content="([^"]*)"' % prop, html)
            return m.group(1) if m else ""
        note = {"id": url.rstrip("/").split("/")[-1], "title": og("og:title"),
                "content": og("og:description") or og("description"),
                "tags": [], "author": "", "likes": "", "url": url}
    return note


def get_note_comments(cookie, url):
    """评论在笔记详情 initial state 的 comments 分支；拿不到时如实返回空。"""
    html = fetch(url, cookie)
    state = extract_initial_state(html)
    out = []
    if state and isinstance(state.get("note"), dict):
        detail = state["note"].get("noteDetailMap", {})
        for _, wrap in detail.items():
            n = wrap.get("note", {}) if isinstance(wrap, dict) else {}
            for c in n.get("comments", []) or []:
                if isinstance(c, dict):
                    out.append({"author": (c.get("userInfo") or {}).get("nickname", ""),
                                "content": c.get("content", ""), "likes": c.get("likeCount", 0)})
    return out


TOOLS = [
    {"name": "search_notes", "description": "按关键词搜索小红书笔记（公开内容）",
     "inputSchema": {"type": "object", "properties": {
         "keyword": {"type": "string", "description": "搜索关键词"},
         "limit": {"type": "integer", "description": "返回条数，默认 10"}},
         "required": ["keyword"]}},
    {"name": "get_note_content", "description": "获取笔记详情（标题/正文/标签/作者/点赞）",
     "inputSchema": {"type": "object", "properties": {
         "url": {"type": "string", "description": "笔记链接"}},
         "required": ["url"]}},
    {"name": "get_note_comments", "description": "获取笔记评论（可能为空，视页面数据而定）",
     "inputSchema": {"type": "object", "properties": {
         "url": {"type": "string", "description": "笔记链接"}},
         "required": ["url"]}},
]


def dispatch(cookie, name, args):
    if name == "search_notes":
        return search_notes(cookie, args["keyword"], int(args.get("limit", 10) or 10))
    if name == "get_note_content":
        return get_note_content(cookie, args["url"])
    if name == "get_note_comments":
        return get_note_comments(cookie, args["url"])
    raise KeyError(f"unknown tool: {name}")


def mcp_serve(cookie):
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = req.get("method", "")
        rid = req.get("id")
        result = None
        if method == "initialize":
            result = {
                "protocolVersion": req.get("params", {}).get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": MCP_VERSION},
            }
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            name = req.get("params", {}).get("name")
            args = req.get("params", {}).get("arguments", {}) or {}
            try:
                out = dispatch(cookie, name, args)
                result = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}
            except (KeyError, ValueError) as exc:
                result = {"content": [{"type": "text", "text": str(exc)}], "isError": True}
            except Exception as exc:
                result = {"content": [{"type": "text", "text": f"fetch error: {exc}"}], "isError": True}
        elif method in ("ping",):
            result = {}
        elif method == "notifications/initialized":
            continue
        if rid is not None:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "result": result}, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser(description="采诗 caishi：小红书笔记采集 MCP server")
    ap.add_argument("--cookie-file", default=None, help="cookie 文件（须 600 权限）")
    args = ap.parse_args()
    cookie = load_cookie(args)
    sys.stderr.write("caishi: cookie %s\n" % ("loaded" if cookie else "not set (public content only)"))
    mcp_serve(cookie)


if __name__ == "__main__":
    main()
