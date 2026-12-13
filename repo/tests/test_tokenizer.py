import unittest

from tinyinfer.tokenizer import count_tokens, tokenize


class TokenizerTests(unittest.TestCase):
    def test_punctuation_is_split_from_words(self):
        self.assertEqual(tokenize("Hello, world!"), ["hello", ",", "world", "!"])

    def test_whitespace_only(self):
        self.assertEqual(tokenize("   "), [])
        self.assertEqual(count_tokens(""), 0)

    def test_apostrophe_stays_inside_word(self):
        self.assertEqual(tokenize("don't stop"), ["don't", "stop"])

    def test_unicode_punctuation(self):
        self.assertEqual(tokenize("你好，世界"), ["你", "好", "，", "世", "界"])


if __name__ == "__main__":
    unittest.main()
