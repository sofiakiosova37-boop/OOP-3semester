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