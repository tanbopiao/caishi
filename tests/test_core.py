"""采诗算子行为测试。"""

import unittest
from caishi.core import CaishiOffice, CaishiError


class TestCaishi(unittest.TestCase):
    def setUp(self):
        self.o = CaishiOffice()

    def test_normalize(self):
        self.assertEqual(CaishiOffice.normalize("  民间\t 有  谣  "), "民间 有 谣")
        self.assertEqual(CaishiOffice.normalize("ABC DEF"), "abc def")

    def test_same_normalized_dedup(self):
        self.o.ingest("风雅  颂", "采诗官甲")
        with self.assertRaisesRegex(CaishiError, "已采"):
            self.o.ingest("风雅 颂 ", "采诗官乙")

    def test_ingest_entry(self):
        entry = self.o.ingest("巷议街谈", "路人")
        self.assertEqual(entry["normalized"], "巷议街谈")
        self.assertEqual(len(entry["digest"]), 64)

    def test_empty_rejected(self):
        with self.assertRaises(CaishiError):
            self.o.ingest("  ", "来源")
        with self.assertRaises(CaishiError):
            self.o.ingest("正文", " ")


if __name__ == "__main__":
    unittest.main()
