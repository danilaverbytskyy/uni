"""Учебная программа для шифрования и расшифрования шифром Виженера.

Поддерживаются русский алфавит (33 буквы, включая Ё) и английский
алфавит (26 букв). Регистр сохраняется; пробелы, цифры и знаки препинания
не изменяются и не сдвигают позицию ключа.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Final


RUSSIAN_ALPHABET: Final[str] = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
ENGLISH_ALPHABET: Final[str] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALPHABETS: Final[dict[str, str]] = {
    "Русский": RUSSIAN_ALPHABET,
    "English": ENGLISH_ALPHABET,
}


def _normalize_key(key: str, alphabet: str) -> str:
    """Проверяет ключ и возвращает его в верхнем регистре."""
    if not key:
        raise ValueError("Введите ключевое слово.")

    normalized: list[str] = []
    for char in key:
        upper_char = char.upper()
        # Проверка len нужна, например, для символов вроде ß,
        # которые при переводе в верхний регистр дают несколько букв.
        if len(upper_char) != 1 or upper_char not in alphabet:
            raise ValueError(
                "Ключ должен содержать только буквы выбранного алфавита "
                "без пробелов, цифр и знаков препинания."
            )
        normalized.append(upper_char)

    return "".join(normalized)


def _transform(text: str, key: str, alphabet: str, decrypt: bool) -> str:
    """Общая логика шифрования и дешифрования шифром Виженера."""
    if not text:
        raise ValueError("Введите исходное сообщение.")

    normalized_key = _normalize_key(key, alphabet)
    alphabet_size = len(alphabet)
    char_to_index = {char: index for index, char in enumerate(alphabet)}

    result: list[str] = []
    key_position = 0

    for char in text:
        upper_char = char.upper()

        if len(upper_char) == 1 and upper_char in char_to_index:
            text_value = char_to_index[upper_char]
            key_char = normalized_key[key_position % len(normalized_key)]
            key_value = char_to_index[key_char]

            if decrypt:
                transformed_value = (text_value - key_value) % alphabet_size
            else:
                transformed_value = (text_value + key_value) % alphabet_size

            transformed_char = alphabet[transformed_value]
            # Сохраняем регистр каждой буквы исходного текста.
            result.append(transformed_char.lower() if char.islower() else transformed_char)
            key_position += 1
        else:
            # Не поддерживаем смешивание русского и английского текста:
            # неизвестные буквы вызывают ошибку, а пунктуация сохраняется.
            if char.isalpha():
                language = "русского" if alphabet == RUSSIAN_ALPHABET else "английского"
                raise ValueError(
                    f"Символ «{char}» не входит в выбранный алфавит. "
                    f"Проверьте язык сообщения (выбран {language} алфавит)."
                )
            result.append(char)

    return "".join(result)


def encrypt_vigenere(text: str, key: str, alphabet: str) -> str:
    """Шифрует текст шифром Виженера."""
    return _transform(text, key, alphabet, decrypt=False)


def decrypt_vigenere(text: str, key: str, alphabet: str) -> str:
    """Расшифровывает текст шифром Виженера."""
    return _transform(text, key, alphabet, decrypt=True)


class VigenereApp:
    """Графический интерфейс программы."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Шифр Виженера — учебная программа")
        self.root.geometry("820x700")
        self.root.minsize(680, 600)

        self.language_var = tk.StringVar(value="Русский")
        self.key_var = tk.StringVar()
        self.status_var = tk.StringVar(
            value="Выберите язык, введите сообщение и ключевое слово."
        )

        self._configure_style()
        self._build_interface()

    def _configure_style(self) -> None:
        style = ttk.Style()
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10))
        style.configure("Section.TLabel", font=("Segoe UI", 11, "bold"))
        style.configure("Action.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 8))
        style.configure("TButton", padding=(9, 6))
        style.configure("TCombobox", padding=5)

    @staticmethod
    def _make_text_area(parent: ttk.Frame, height: int) -> tuple[ttk.Frame, tk.Text]:
        frame = ttk.Frame(parent)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        text_widget = tk.Text(
            frame,
            height=height,
            wrap="word",
            font=("Consolas", 11),
            padx=10,
            pady=9,
            undo=True,
            relief="solid",
            borderwidth=1,
        )
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)

        text_widget.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        return frame, text_widget

    def _build_interface(self) -> None:
        outer = ttk.Frame(self.root, padding=(22, 18))
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(4, weight=1)
        outer.rowconfigure(7, weight=1)

        ttk.Label(outer, text="Шифр Виженера", style="Title.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            outer,
            text="Шифрование и расшифрование сообщений на русском и английском языках",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(3, 16))

        settings = ttk.Frame(outer)
        settings.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        settings.columnconfigure(1, weight=1)
        ttk.Label(settings, text="Язык сообщения:").grid(row=0, column=0, sticky="w", padx=(0, 10))
        language_box = ttk.Combobox(
            settings,
            textvariable=self.language_var,
            values=tuple(ALPHABETS.keys()),
            state="readonly",
            width=18,
        )
        language_box.grid(row=0, column=1, sticky="w")

        ttk.Label(settings, text="Ключевое слово:").grid(
            row=0, column=2, sticky="w", padx=(24, 10)
        )
        key_entry = ttk.Entry(settings, textvariable=self.key_var, width=22)
        key_entry.grid(row=0, column=3, sticky="ew")

        ttk.Label(outer, text="Сообщение для обработки (текст или шифртекст)", style="Section.TLabel").grid(
            row=3, column=0, sticky="w", pady=(0, 6)
        )
        input_frame, self.input_text = self._make_text_area(outer, height=8)
        input_frame.grid(row=4, column=0, sticky="nsew")

        actions = ttk.Frame(outer)
        actions.grid(row=5, column=0, sticky="ew", pady=14)
        for column in (0, 1):
            actions.columnconfigure(column, weight=1)
        ttk.Button(
            actions,
            text="Зашифровать",
            style="Action.TButton",
            command=lambda: self._process(decrypt=False),
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(
            actions,
            text="Расшифровать",
            style="Action.TButton",
            command=lambda: self._process(decrypt=True),
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        ttk.Label(outer, text="Результат", style="Section.TLabel").grid(
            row=6, column=0, sticky="w", pady=(0, 6)
        )
        output_frame, self.output_text = self._make_text_area(outer, height=8)
        output_frame.grid(row=7, column=0, sticky="nsew")

        output_actions = ttk.Frame(outer)
        output_actions.grid(row=8, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(output_actions, text="Копировать результат", command=self._copy_result).pack(
            side="left"
        )
        ttk.Button(
            output_actions,
            text="Перенести результат в поле ввода",
            command=self._use_result_as_input,
        ).pack(side="left", padx=(8, 0))
        ttk.Button(output_actions, text="Очистить", command=self._clear).pack(
            side="left", padx=(8, 0)
        )

        status = ttk.Label(
            outer,
            textvariable=self.status_var,
            anchor="w",
            relief="groove",
            padding=(8, 6),
        )
        status.grid(row=9, column=0, sticky="ew", pady=(12, 0))

    def _process(self, decrypt: bool) -> None:
        text = self.input_text.get("1.0", "end-1c")
        key = self.key_var.get()
        alphabet = ALPHABETS[self.language_var.get()]

        try:
            if decrypt:
                result = decrypt_vigenere(text, key, alphabet)
                operation = "Расшифрование"
            else:
                result = encrypt_vigenere(text, key, alphabet)
                operation = "Шифрование"
        except ValueError as error:
            messagebox.showerror("Ошибка ввода", str(error), parent=self.root)
            self.status_var.set("Операция не выполнена. Проверьте сообщение и ключ.")
            return

        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", result)
        self.status_var.set(f"{operation} выполнено успешно. Обработано символов: {sum(c.isalpha() for c in text)}.")

    def _copy_result(self) -> None:
        result = self.output_text.get("1.0", "end-1c")
        if not result:
            messagebox.showinfo("Копирование", "Сначала получите результат.", parent=self.root)
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(result)
        self.status_var.set("Результат скопирован в буфер обмена.")

    def _use_result_as_input(self) -> None:
        """Переносит полученный шифртекст/текст в поле для следующей операции."""
        result = self.output_text.get("1.0", "end-1c")
        if not result:
            messagebox.showinfo(
                "Перенос результата",
                "Сначала выполните шифрование или расшифрование.",
                parent=self.root,
            )
            return

        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", result)
        self.status_var.set(
            "Результат перенесён в поле ввода. Теперь можно выполнить обратную операцию."
        )
        self.input_text.focus_set()

    def _clear(self) -> None:
        self.input_text.delete("1.0", "end")
        self.output_text.delete("1.0", "end")
        self.key_var.set("")
        self.status_var.set("Поля очищены. Введите новое сообщение и ключ.")
        self.input_text.focus_set()


def main() -> None:
    root = tk.Tk()
    VigenereApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
