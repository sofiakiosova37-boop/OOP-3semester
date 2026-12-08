import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import traceback

from command import CommandHistory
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