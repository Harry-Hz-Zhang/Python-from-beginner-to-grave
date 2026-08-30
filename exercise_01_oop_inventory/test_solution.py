import unittest


class MyTestCase(unittest.TestCase):
    def test_template_smoke(self) -> None:
        """题目目录的默认模板必须保持可运行；学习者应在此补充真实断言。"""

        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
