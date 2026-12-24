"""采诗 —— 情报采集算子 v1

道统出处：《礼记·王制》：「命大师陈诗以观民风。」
采诗之官，巡行列国，采谣纳言，去芜存菁。

工程映射：体系情报采集层。情报文本规范化（去首尾空白、
压并连续空白、统一小写）、摘要去重、来源留痕。

铭文：陈诗观风，去芜存菁。
"""

from __future__ import annotations

import copy
import hashlib
import re
from typing import Any, Dict, List

_WS = re.compile(r"\s+")


class CaishiError(Exception):
    """采诗算子业务异常。"""


class CaishiOffice:
    """采诗署：情报规范化采集。

    - normalize：文本规范化（去首尾空白、压并空白、统一小写）。
    - ingest：采集情报；规范化后同摘要去重。
    - digest_of：任意文本的规范化摘要。
    - items：导出情报册（只读深拷贝）。
    """

    def __init__(self) -> None:
        self.items: List[Dict[str, Any]] = []
        self._digests: set = set()
        self.events: List[Dict[str, Any]] = []

    def _log(self, kind: str, detail: Dict[str, Any]) -> None:
        self.events.append({"kind": kind, "detail": detail})

    @staticmethod
    def normalize(text: str) -> str:
        """规范化：去首尾空白、压并连续空白、统一小写。"""
        return _WS.sub(" ", text).strip().lower()

    @classmethod
    def digest_of(cls, text: str) -> str:
        """规范化文本 → SHA-256 摘要。"""
        return hashlib.sha256(cls.normalize(text).encode("utf-8")).hexdigest()

    def ingest(self, text: str, source: str) -> Dict[str, Any]:
        """采集情报。正文与来源不可空；同摘要去重。"""
        if not text.strip() or not source.strip():
            raise CaishiError("正文与来源不可为空")
        normalized = self.normalize(text)
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        if digest in self._digests:
            self._log("deduped", {"digest": digest})
            raise CaishiError("同摘要情报已采，不重复登记")
        self._digests.add(digest)
        entry = {"digest": digest, "normalized": normalized,
                 "source": source.strip()}
        self.items.append(entry)
        self._log("ingested", {"digest": digest, "source": source.strip()})
        return dict(entry)

    def ledger(self) -> List[Dict[str, Any]]:
        """导出事件留痕（只读深拷贝）。"""
        return copy.deepcopy(self.events)
