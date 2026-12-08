import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import traceback

from command import CommandHistory, SORT_AVERAGE, SORT_NAME
from editor import TableEditor
from files import FileFormatError, TsvStorage
from students import Group

APP_TITLE = "Успішність групи"
FILE_TYPES = [("Текстові файли", "*.txt *.tsv"), ("Усі файли", "*.*")]
DEFAULT_SUBJECTS = ("Математика", "Фізика", "Програмування")

def _fmt(value, suffix=""):
    return "—" if value is None else f"{value:.2f}{suffix}"


def build_statistics_text(group):
    lines = [
        f"Група: {group.name}",
        f"Кількість студентів: {len(group)}",
        f"Середній бал групи: {_fmt(group.average())}",
        f"Успішність (без боргів): {group.success_rate():.1f}%",
        f"Якість знань (усі бали від 75): {group.quality_rate():.1f}%",
    ]
    best, worst = group.best(), group.worst()
    if best is not None:
        lines.append(f"Найкращий: {best.name} ({_fmt(best.average())})")
        lines.append(f"Найгірший: {worst.name} ({_fmt(worst.average())})")
    lines.append("")
    lines.append("Середній бал за предметами:")
    for subject in group.subjects:
        lines.append(f"  {subject}: {_fmt(group.subject_average(subject))}")
    lines.append("")
    lines.append("Розподіл студентів за оцінками:")
    for label, count in group.distribution().items():
        lines.append(f"  {label}: {count}")
    return "\n".join(lines)


def build_rating_text(group):
    ranked = group.rating()
    if not ranked:
        return "Немає студентів з виставленими оцінками."
    lines = []
    for place, student in enumerate(ranked, start=1):
        lines.append(f"{place:>2}. {student.name} — {_fmt(student.average())} "
                     f"({student.label()})")
    return "\n".join(lines)

class Tooltip:
    def __init__(self, widget, text, delay=500):
        self.widget, self.text, self.delay = widget, text, delay
        self._after = None
        self._tip = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, event=None):
        self._hide()
        self._after = self.widget.after(self.delay, self._show)

    def _show(self):
        x = self.widget.winfo_rootx() + 10
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self._tip = tk.Toplevel(self.widget)
        self._tip.wm_overrideredirect(True)
        self._tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self._tip, text=self.text, background="#ffffe0", relief="solid",
                 borderwidth=1, padx=4, pady=2).pack()

    def _hide(self, event=None):
        if self._after is not None:
            self.widget.after_cancel(self._after)
            self._after = None
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None


class Toolbar(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self._buttons = {}

    def add_button(self, key, text, command, tooltip):
        button = ttk.Button(self, text=text, command=command)
        button.pack(side="left", padx=2, pady=2)
        Tooltip(button, tooltip)
        self._buttons[key] = button

    def add_separator(self):
        ttk.Separator(self, orient="vertical").pack(side="left", fill="y", padx=4, pady=2)

    def set_enabled(self, key, enabled):
        self._buttons[key].state(["!disabled"] if enabled else ["disabled"])


class MainWindow:
    def __init__(self, path=None):
        self.root = tk.Tk()
        self.root.report_callback_exception = self._show_error
        self.root.geometry("950x500")
        self.root.minsize(500, 300)

        self.storage = TsvStorage()          
        self.history = CommandHistory()
        self.path = None
        self.modified = False

        self._build_menu()
        self.toolbar = self._build_toolbar()
        self.toolbar.pack(side="top", fill="x")
        self.status = ttk.Label(self.root, relief="sunken", anchor="w", padding=(6, 2))
        self.status.pack(side="bottom", fill="x")
        self.editor = TableEditor(self.root, self._empty_group(), self.history,
                                  on_change=self._on_change)
        self.editor.pack(side="top", fill="both", expand=True)

        self._bind_keys()
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self._update_ui()
        if path:
            self._load(path)

    def _show_error(self, exc_type, exc, tb):
        import traceback
        messagebox.showerror("Помилка", "".join(traceback.format_exception(exc_type, exc, tb)))

    def run(self):
        self.root.mainloop()

    def _build_menu(self):
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Новий", accelerator="Ctrl+N", command=self.new_group)
        file_menu.add_command(label="Відкрити...", accelerator="Ctrl+O", command=self.open_file)
        file_menu.add_command(label="Зберегти", accelerator="Ctrl+S", command=self.save_file)
        file_menu.add_command(label="Зберегти як...", command=self.save_file_as)
        file_menu.add_separator()
        file_menu.add_command(label="Вихід", command=self.quit)
        menubar.add_cascade(label="Файл", menu=file_menu)

        self.edit_menu = tk.Menu(menubar, tearoff=0)
        self.edit_menu.add_command(label="Відмінити", accelerator="Ctrl+Z",
                                   command=self.undo)                    # індекс 0
        self.edit_menu.add_separator()
        self.edit_menu.add_command(label="Додати студента", command=self.add_student)
        self.edit_menu.add_command(label="Видалити студента", command=self.delete_student)
        menubar.add_cascade(label="Правка", menu=self.edit_menu)
       
        sort_menu = tk.Menu(menubar, tearoff=0)
        sort_menu.add_command(label="За ПІБ (А → Я)",
                              command=lambda: self.editor.sort_by(SORT_NAME, False))
        sort_menu.add_command(label="За ПІБ (Я → А)",
                              command=lambda: self.editor.sort_by(SORT_NAME, True))
        sort_menu.add_separator()
        sort_menu.add_command(label="За балом (від кращих до гірших)",
                              command=lambda: self.editor.sort_by(SORT_AVERAGE, True))
        sort_menu.add_command(label="За балом (від гірших до кращих)",
                              command=lambda: self.editor.sort_by(SORT_AVERAGE, False))
        menubar.add_cascade(label="Сортування", menu=sort_menu)

        calc_menu = tk.Menu(menubar, tearoff=0)
        calc_menu.add_command(label="Статистика групи", command=self.show_statistics)
        calc_menu.add_command(label="Рейтинг", command=self.show_rating)
        menubar.add_cascade(label="Розрахунки", menu=calc_menu)
        self.root.config(menu=menubar)

    def _build_toolbar(self):
        bar = Toolbar(self.root)
        bar.add_button("new", "Новий", self.new_group, "Створити нову групу")
        bar.add_button("open", "Відкрити", self.open_file, "Відкрити файл групи")
        bar.add_button("save", "Зберегти", self.save_file, "Зберегти зміни у файл")
        bar.add_separator()
        bar.add_button("add", "Додати", self.add_student, "Додати студента в кінець таблиці")
        bar.add_button("delete", "Видалити", self.delete_student, "Видалити виділеного студента")
        bar.add_button("undo", "Відмінити", self.undo, "Відмінити останню операцію (Ctrl+Z)")
        bar.add_separator()
        bar.add_button("stats", "Статистика", self.show_statistics,
                       "Середній бал, успішність, розподіл оцінок")
        bar.add_button("rating", "Рейтинг", self.show_rating,
                       "Студенти за спаданням середнього балу")
        return bar

    def _bind_keys(self):
        actions = {"z": self.undo, "s": self.save_file,
                   "o": self.open_file, "n": self.new_group}
        for key, action in actions.items():
            self.root.bind(f"<Control-{key}>", lambda e, a=action: a())
        if sys.platform == "win32":
            codes = {90: self.undo, 83: self.save_file, 79: self.open_file, 78: self.new_group}
            self.root.bind("<Control-KeyPress>",
                           lambda e: codes[e.keycode]() if e.keycode in codes else None)

    # --- стан інтерфейсу -------------------------------------------------
    def _on_change(self):
        self.modified = True
        self._update_ui()

    def _update_ui(self):
        name = os.path.basename(self.path) if self.path else "Без назви"
        self.root.title(f"{'*' if self.modified else ''}{name} — {APP_TITLE}")

        can_undo = self.history.can_undo()
        label = f"Відмінити: {self.history.undo_description()}" if can_undo else "Відмінити"
        self.edit_menu.entryconfig(0, label=label, state="normal" if can_undo else "disabled")
        self.toolbar.set_enabled("undo", can_undo)

        group = self.editor.group
        avg = group.average()
        self.status.config(
            text=f"Студентів: {len(group)}   |   Середній бал групи: {_fmt(avg)}   |   "
                 f"Успішність: {group.success_rate():.1f}%   |   "
                 f"Якість знань: {group.quality_rate():.1f}%")

    # --- файли -------------------------------------------------------------
    def _empty_group(self):
        group = Group("Нова група")
        for subject in DEFAULT_SUBJECTS:
            group.add_subject(subject)
        return group

    def _confirm_discard(self):
        if not self.modified:
            return True
        answer = messagebox.askyesnocancel(APP_TITLE, "Зберегти зміни перед продовженням?")
        if answer is None:
            return False
        return self.save_file() if answer else True

    def new_group(self):
        if not self._confirm_discard():
            return
        self.editor.set_group(self._empty_group())
        self.path, self.modified = None, False
        self._update_ui()

    def open_file(self):
        if not self._confirm_discard():
            return
        path = filedialog.askopenfilename(title="Відкрити", filetypes=FILE_TYPES)
        if path:
            self._load(path)

    def _load(self, path):
        try:
            group = self.storage.load(path)
        except (OSError, UnicodeDecodeError, FileFormatError) as error:
            messagebox.showerror("Помилка відкриття", f"Не вдалося відкрити файл:\n{error}")
            return
        self.editor.set_group(group)
        self.path, self.modified = path, False
        self._update_ui()

    def save_file(self):
        if self.path is None:
            return self.save_file_as()
        return self._write(self.path)

    def save_file_as(self):
        path = filedialog.asksaveasfilename(
            title="Зберегти як", filetypes=FILE_TYPES, defaultextension=".txt",
            initialfile=os.path.basename(self.path) if self.path else "group.txt")
        return self._write(path) if path else False

    def _write(self, path):
        try:
            self.storage.save(self.editor.group, path)
        except OSError as error:
            messagebox.showerror("Помилка запису", f"Не вдалося записати файл:\n{error}")
            return False
        self.path, self.modified = path, False
        self._update_ui()
        return True

    # --- редагування -----------------------------------------------------------
    def undo(self):
        self.editor.undo()

    def add_student(self):
        self.editor.add_student()

    def delete_student(self):
        if not self.editor.delete_selected():
            messagebox.showinfo(APP_TITLE, "Спочатку виберіть студента в таблиці.")

    # --- розрахунки ----------------------------------------------------------
    def show_statistics(self):
        self._show_text("Статистика групи", build_statistics_text(self.editor.group))

    def show_rating(self):
        self._show_text("Рейтинг студентів", build_rating_text(self.editor.group))

    def _show_text(self, title, text):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        box = tk.Text(dialog, width=55, height=min(30, text.count("\n") + 2),
                      wrap="word", padx=8, pady=8)
        box.insert("1.0", text)
        box.config(state="disabled")
        box.pack(fill="both", expand=True)
        ttk.Button(dialog, text="Закрити", command=dialog.destroy).pack(pady=6)
        dialog.bind("<Escape>", lambda e: dialog.destroy())
        dialog.focus_set()

    def quit(self):
        if self._confirm_discard():
            self.root.destroy()
