import tkinter as tk
from tkinter import messagebox, ttk

from command import (
    ID_FIELD,
    NAME_FIELD,
    AddStudentCommand,
    CommandHistory,
    DeleteStudentCommand,
    EditCellCommand,
)
from students import Student

AVG_FIELD = "_average"
LABEL_FIELD = "_label"
READONLY_FIELDS = (AVG_FIELD, LABEL_FIELD)