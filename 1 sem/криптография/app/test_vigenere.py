"""Автоматические тесты для программы vigenere.py.

Запуск из папки с файлами:
    python -m unittest -v test_vigenere.py
"""

import unittest

from vigenere import (
    ENGLISH_ALPHABET,
    RUSSIAN_ALPHABET,
    decrypt_vigenere,
    encrypt_vigenere,
)


class VigenereTests(unittest.TestCase):
    def test_english_reference_example(self):
        encrypted = encrypt_vigenere(
            "ATTACKATDAWN", "LEMON", ENGLISH_ALPHABET
        )
        self.assertEqual(encrypted, "LXFOPVEFRNHR")
        self.assertEqual(
            decrypt_vigenere(encrypted, "LEMON", ENGLISH_ALPHABET),
            "ATTACKATDAWN",
        )

    def test_russian_reference_example(self):
        encrypted = encrypt_vigenere("лемон", "лемон", RUSSIAN_ALPHABET)
        self.assertEqual(encrypted, "чйщэы")
        self.assertEqual(
            decrypt_vigenere(encrypted, "лемон", RUSSIAN_ALPHABET),
            "лемон",
        )

    def test_russian_text_round_trip_with_punctuation_and_yo(self):
        original = "Привет, мир! Ёжик 2026."
        key = "КЛЮЧ"
        encrypted = encrypt_vigenere(original, key, RUSSIAN_ALPHABET)
        self.assertEqual(
            decrypt_vigenere(encrypted, key, RUSSIAN_ALPHABET), original
        )

    def test_english_text_round_trip_and_case(self):
        original = "Attack at Dawn!"
        key = "lemon"
        encrypted = encrypt_vigenere(original, key, ENGLISH_ALPHABET)
        self.assertEqual(encrypted, "Lxfopv ef Rnhr!")
        self.assertEqual(
            decrypt_vigenere(encrypted, key, ENGLISH_ALPHABET), original
        )

    def test_punctuation_does_not_advance_key(self):
        plain = "ABCDEF"
        punctuated = "ABC, DEF!"
        encrypted_plain = encrypt_vigenere(plain, "KEY", ENGLISH_ALPHABET)
        encrypted_punctuated = encrypt_vigenere(
            punctuated, "KEY", ENGLISH_ALPHABET
        )
        letters_only = "".join(c for c in encrypted_punctuated if c.isalpha())
        self.assertEqual(letters_only, encrypted_plain)
        self.assertIn(", ", encrypted_punctuated)
        self.assertTrue(encrypted_punctuated.endswith("!"))

    def test_key_longer_than_message(self):
        encrypted = encrypt_vigenere("ABC", "LONGKEY", ENGLISH_ALPHABET)
        self.assertEqual(
            decrypt_vigenere(encrypted, "LONGKEY", ENGLISH_ALPHABET), "ABC"
        )

    def test_single_letter_key(self):
        self.assertEqual(
            encrypt_vigenere("AAAA", "B", ENGLISH_ALPHABET), "BBBB"
        )

    def test_empty_message_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "исходное сообщение"):
            encrypt_vigenere("", "KEY", ENGLISH_ALPHABET)

    def test_empty_key_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "ключевое слово"):
            encrypt_vigenere("HELLO", "", ENGLISH_ALPHABET)

    def test_key_with_non_alphabet_characters_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "только буквы"):
            encrypt_vigenere("HELLO", "KEY 1", ENGLISH_ALPHABET)

    def test_text_from_wrong_alphabet_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "не входит в выбранный алфавит"):
            encrypt_vigenere("HELLO мир", "KEY", ENGLISH_ALPHABET)

    def test_key_from_wrong_language_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "только буквы"):
            encrypt_vigenere("ПРИВЕТ", "KEY", RUSSIAN_ALPHABET)


if __name__ == "__main__":
    unittest.main(verbosity=2)
