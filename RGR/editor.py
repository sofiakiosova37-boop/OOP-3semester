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

class TableEditor(ttk.Frame):
    def __init__(self, master, group, history=None, on_change=None):
        super().__init__(master)
        self.group = group
        self.history = history if history is not None else CommandHistory()
        self.on_change = on_change
        self.fields = []
        self.row_students = {}
        self.edit_info = None  

        self.tree = ttk.Treeview(self, show="headings", selectmode="browse")
        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.tree.tag_configure("debt", background="#ffe0e0")
        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Button-1>", self.on_single_click)
        self.set_group(group)

    def set_group(self, group):
        self.cancel_edit()
        self.group = group
        self.history.clear()
        self.rebuild_columns()
        self.refresh()

    def rebuild_columns(self):
        
        self.fields = [
            NAME_FIELD,
            ID_FIELD,
            *self.group.get_subjects() if hasattr(self.group, "get_subjects") else self.group.subjects,
            AVG_FIELD,
            LABEL_FIELD,
        ]
        titles = [
            "ПІБ",
            "Залікова",
            *(self.group.get_subjects() if hasattr(self.group, "get_subjects") else self.group.subjects),
            "Середній бал",
            "Оцінка",
        ]
        col_ids = [f"c{i}" for i in range(len(self.fields))]
        self.tree["columns"] = col_ids

        for i, (col_id, title) in enumerate(zip(col_ids, titles)):
            self.tree.heading(col_id, text=title)
            is_name = i == 0
            anchor = "w" if i in (0, 1, len(col_ids) - 1) else "center"
            self.tree.column(
                col_id,
                width=220 if is_name else 110,
                minwidth=70,
                stretch=is_name,
                anchor=anchor,
            )