import dbm
import shelve
import tkinter as tk
from pathlib import Path
from statistics import mean, pstdev
from tkinter import filedialog, messagebox, ttk


COLUMNS = {
    "Название": "name",
    "Исполнитель": "author",
    "Год": "year",
    "Длительность (с)": "duration",
    "Жанр": "genre",
}
NUMERIC = ("Год", "Длительность (с)")
DB_PATH = str(Path(__file__).with_name("songs_db"))


class Song:
    def __init__(self, name, author, year, duration, genre):
        self.name = name.strip()
        self.author = author.strip()
        self.genre = genre.strip()
        if not all((self.name, self.author, self.genre)):
            raise ValueError("Заполни название, исполнителя и жанр.")
        try:
            self.year = int(year)
            self.duration = int(duration)
        except ValueError:
            raise ValueError("Год и длительность должны быть целыми числами.") from None
        if self.year <= 0 or self.duration <= 0:
            raise ValueError("Год и длительность должны быть больше нуля.")

    def values(self):
        return self.name, self.author, self.year, self.duration, self.genre


class Application(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=8)
        self.pack(fill="both", expand=True)
        self.songs = []
        self.visible = []
        self.create_widgets()

    def create_widgets(self):
        files = ttk.Frame(self)
        files.pack(fill="x", pady=(0, 6))
        for text, command in (
            ("Загрузить TXT", self.load_text),
            ("Сохранить", self.save),
            ("Открыть сохранённое", self.open_saved),
        ):
            ttk.Button(files, text=text, command=command).pack(side="left", padx=(0, 6))

        table = ttk.Frame(self)
        table.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            table, columns=tuple(COLUMNS.values()), show="headings", height=7
        )
        for (label, field), width in zip(COLUMNS.items(), (185, 170, 72, 140, 115)):
            self.tree.heading(field, text=label)
            anchor = "center" if label in NUMERIC else "w"
            self.tree.column(field, width=width, anchor=anchor)
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        scroll.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(fill="both", expand=True)

        form = ttk.LabelFrame(self, text="Новая песня", padding=5)
        form.pack(fill="x", pady=(6, 3))
        self.entries = []
        for i, (label, width) in enumerate(zip(COLUMNS, (22, 21, 7, 16, 13))):
            ttk.Label(form, text=label).grid(row=0, column=i, sticky="w")
            entry = ttk.Entry(form, width=width)
            entry.grid(row=1, column=i, padx=(0, 5))
            self.entries.append(entry)
        ttk.Button(form, text="Добавить", command=self.add_song).grid(row=1, column=5)

        sort = ttk.Frame(self)
        sort.pack(fill="x", pady=3)
        ttk.Label(sort, text="Сортировка").pack(side="left", padx=(0, 6))
        self.sort_field = self.combo(sort, tuple(COLUMNS))
        self.sort_order = self.combo(sort, ("По возрастанию", "По убыванию"))
        ttk.Button(sort, text="Сортировать", command=self.sort_songs).pack(side="left")

        filter_row = ttk.Frame(self)
        filter_row.pack(fill="x", pady=3)
        ttk.Label(filter_row, text="Фильтр").pack(side="left", padx=(0, 6))
        self.filter_field = self.combo(filter_row, tuple(COLUMNS))
        self.filter_value = ttk.Entry(filter_row, width=20)
        self.filter_value.pack(side="left", padx=(0, 6))
        ttk.Button(filter_row, text="Применить", command=self.filter_songs).pack(side="left")
        reset = ttk.Button(filter_row, text="Сбросить", command=self.reset_filter)
        reset.pack(side="left", padx=6)

        stats = ttk.Frame(self)
        stats.pack(fill="x", pady=3)
        ttk.Label(stats, text="Статистика").pack(side="left", padx=(0, 6))
        self.stats_field = self.combo(stats, NUMERIC)
        ttk.Button(stats, text="Рассчитать", command=self.calculate).pack(side="left")
        self.stats_result = ttk.Label(self)
        self.stats_result.pack(anchor="w", pady=2)

        self.status = ttk.Label(self, text="Загрузи список песен или добавь песню.")
        self.status.pack(anchor="w", pady=(3, 0))

    def combo(self, parent, values):
        box = ttk.Combobox(parent, values=values, state="readonly", width=18)
        box.current(0)
        box.pack(side="left", padx=(0, 6))
        return box

    def show(self, songs, action):
        self.visible = list(songs)
        self.tree.delete(*self.tree.get_children())
        for song in self.visible:
            self.tree.insert("", "end", values=song.values())
        self.stats_result.config(text="")
        count = f"Показано песен: {len(self.visible)} из {len(self.songs)}."
        self.status.config(text=f"{action}. {count}")

    def load_text(self):
        path = filedialog.askopenfilename(filetypes=[("Текстовые файлы", "*.txt")])
        if not path:
            return

        songs = []
        try:
            with open(path, encoding="utf-8-sig") as file:
                for number, line in enumerate(file, 1):
                    if not line.strip():
                        continue
                    fields = line.rstrip().split(";")
                    if len(fields) != 5:
                        raise ValueError(f"Строка {number}: нужно пять полей через «;».")
                    try:
                        songs.append(Song(*fields))
                    except ValueError as error:
                        raise ValueError(f"Строка {number}: {error}") from None
        except (OSError, ValueError) as error:
            messagebox.showerror("Ошибка загрузки", str(error))
            return

        self.songs = songs
        self.reset_filter(f"Загружен файл {Path(path).name}")

    def add_song(self):
        try:
            song = Song(*(entry.get() for entry in self.entries))
        except ValueError as error:
            messagebox.showerror("Ошибка ввода", str(error))
            return

        self.songs.append(song)
        for entry in self.entries:
            entry.delete(0, "end")
        self.reset_filter(f"Добавлена песня «{song.name}»")
        self.tree.see(self.tree.get_children()[-1])

    def save(self):
        try:
            with shelve.open(DB_PATH) as db:
                db["songs"] = [song.values() for song in self.songs]
        except dbm.error as error:
            messagebox.showerror("Ошибка сохранения", str(error))
            return
        self.status.config(text=f"В songs_db сохранено песен: {len(self.songs)}.")

    def open_saved(self):
        try:
            with shelve.open(DB_PATH, flag="r") as db:
                songs = [Song(*values) for values in db.get("songs", [])]
        except dbm.error:
            messagebox.showerror("Ошибка открытия", "Не удалось открыть список.")
            return

        self.songs = songs
        self.reset_filter("Открыт сохранённый список")

    def sort_songs(self):
        label = self.sort_field.get()
        field = COLUMNS[label]
        order = self.sort_order.get()

        def sort_key(song):
            value = getattr(song, field)
            return value.casefold() if isinstance(value, str) else value

        songs = sorted(self.visible, key=sort_key, reverse=order == "По убыванию")
        self.show(songs, f"Сортировка по полю «{label}», {order.lower()}")

    def filter_songs(self):
        label = self.filter_field.get()
        field = COLUMNS[label]
        criterion = self.filter_value.get().strip()
        if not criterion:
            self.reset_filter()
            return

        if label in NUMERIC:
            try:
                number = int(criterion)
            except ValueError:
                messagebox.showerror("Ошибка фильтра", "Введи целое число.")
                return
            songs = [song for song in self.songs if getattr(song, field) == number]
        else:
            criterion_lower = criterion.casefold()
            songs = [
                song for song in self.songs
                if criterion_lower in getattr(song, field).casefold()
            ]
        self.show(songs, f"Фильтр по полю «{label}», значение «{criterion}»")

    def reset_filter(self, action="Фильтр сброшен"):
        self.filter_value.delete(0, "end")
        self.show(self.songs, action)

    def calculate(self):
        if not self.visible:
            self.stats_result.config(text="В таблице нет данных для расчёта.")
            return

        label = self.stats_field.get()
        field = COLUMNS[label]
        values = [getattr(song, field) for song in self.visible]
        self.stats_result.config(
            text=f"{label} — мин. {min(values)}, макс. {max(values)}, "
                 f"среднее {mean(values):.2f}, ст. отклонение {pstdev(values):.2f}"
        )


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Зарубежная эстрада — вариант 15")
    root.minsize(750, 440)
    Application(root)
    root.mainloop()
