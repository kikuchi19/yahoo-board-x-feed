import unittest

import main


class MainTests(unittest.TestCase):
    def test_extract_candidate_codes(self):
        html = '<a href="/quote/7203.T/bbs">トヨタ</a><a href="/quote/7203.T">top</a><a href="/quote/9984.T/bbs">ソフトバンク</a>'
        self.assertEqual(main.extract_candidate_codes(html), ["7203", "9984"])

    def test_extract_comment_count_from_json(self):
        html = '<script>{"commentCount":1234}</script>'
        self.assertEqual(main.extract_comment_count(html), 1234)

    def test_calculate_momentum(self):
        previous = {"7203": 100, "9984": 50, "6758": 400}
        current = {"7203": 106, "9984": 45, "6758": 410, "8306": 20}
        ranked = main.calculate_momentum(previous, current)
        self.assertEqual(ranked, [("6758", 10, 410), ("7203", 6, 106)])

    def test_build_tweet(self):
        text = main.build_tweet([("7203", 12, 1234)])
        self.assertIn("7203", text)
        self.assertIn("+12", text)
        self.assertIn("https://finance.yahoo.co.jp/quote/7203.T/bbs", text)


if __name__ == "__main__":
    unittest.main()
