import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from command import CommandHistory
from editor import TableEditor
from files import FileFormatError, TsvStorage
from students import Group

APP_TITLE = "Успішність групи"
FILE_TYPES = [("Текстові файли", "*.txt *.tsv"), ("Усі файли", "*.*")]
DEFAULT_SUBJECTS = ("Математика", "Фізика", "Програмування")


