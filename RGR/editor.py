import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from command import (
    ID_FIELD,
    NAME_FIELD,
    SORT_AVERAGE,
    SORT_NAME,
    AddStudentCommand,
    CommandHistory,
    DeleteStudentCommand,
    EditCellCommand,
    RenameSubjectCommand,
    SortCommand,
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
        self.sort_desc = {SORT_NAME: True, SORT_AVERAGE: False}

    def set_group(self, group):
        self.cancel_edit()
        self.group = group
        self.history.clear()
        self.rebuild_columns()
        self.refresh()

    def rebuild_columns(self):
        subjects = self.group.subjects
        self.fields = [
            NAME_FIELD,
            ID_FIELD,
            *subjects,
            AVG_FIELD,
            LABEL_FIELD,
        ]
        titles = [
            "ПІБ",
            "Залікова",
            *subjects,
            "Середній бал",
            "Оцінка",
        ]
        col_ids = [f"c{i}" for i in range(len(self.fields))]
        self.tree["columns"] = col_ids

        for i, (col_id, title) in enumerate(zip(col_ids, titles)):
            self.tree.heading(col_id, text=title, command=lambda f=self.fields[i]: self.on_heading_click(f))
            is_name = i == 0
            anchor = "w" if i in (0, 1, len(col_ids) - 1) else "center"
            self.tree.column(
                col_id,
                width=220 if is_name else 110,
                minwidth=70,
                stretch=is_name,
                anchor=anchor,
            )

    def refresh(self, select=None):
        self.cancel_edit()
        if select is None:
            select = self.selected_student()

        self.tree.delete(*self.tree.get_children())
        self.row_students.clear()

        selected_iid = None
        for student in self.group:
            tags = ("debt",) if student.debts() else ()
            values = [self.cell_text(student, field) for field in self.fields]
            iid = self.tree.insert("", "end", values=values, tags=tags)
            self.row_students[iid] = student
            if student is select:
                selected_iid = iid

        if selected_iid:
            self.tree.selection_set(selected_iid)
            self.tree.see(selected_iid)

    def cell_text(self, student, field):
        if field == NAME_FIELD:
            return student.name
        if field == ID_FIELD:
            return student.record_id
        if field == AVG_FIELD:
            avg = student.average()
            return "" if avg is None else f"{avg:.2f}"
        if field == LABEL_FIELD:
            label = student.label()
            return "" if label == "-" else label
        grade = student.get_grade(field)
        return "" if grade is None else str(grade)

    def selected_student(self):
        selected = self.tree.selection()
        if not selected:
            return None
        return self.row_students.get(selected[0])

    def on_single_click(self, event):
        self.cancel_edit()

    def on_double_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region == "heading":
            self.rename_subject_at(event.x)
            return
        if region != "cell":
            return
        iid = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)
        if not iid or not col:
            return
        self.begin_edit(iid, int(col[1:]) - 1)

    def begin_edit(self, iid, col_index):
        self.cancel_edit()
        if col_index < 0 or col_index >= len(self.fields):
            return
        field = self.fields[col_index]
        student = self.row_students.get(iid)
        if field in READONLY_FIELDS or student is None:
            return

        box = self.tree.bbox(iid, f"c{col_index}")
        if not box:
            return

        x, y, w, h = box
        entry = ttk.Entry(self.tree)
        entry.insert(0, self.cell_text(student, field))
        entry.select_range(0, "end")
        entry.icursor("end")
        entry.place(x=x, y=y, width=w, height=h)
        entry.focus_set()

        entry.bind("<Return>", self.commit_edit)
        entry.bind("<KP_Enter>", self.commit_edit)
        entry.bind("<Escape>", lambda e: self.cancel_edit())

        self.edit_info = (entry, student, field)

    def commit_edit(self, event=None):
        if not self.edit_info:
            return
        entry, student, field = self.edit_info
        new_value = entry.get().strip()
        self.cancel_edit()

        if new_value == self.cell_text(student, field):
            return

        try:
            self.history.do(EditCellCommand(self.group, student, field, new_value))
        except ValueError as err:
            messagebox.showerror("Некоректне значення", str(err), parent=self)
            return

        self.refresh(select=student)
        if self.on_change:
            self.on_change()

    def cancel_edit(self):
        if not self.edit_info:
            return
        entry = self.edit_info[0]
        self.edit_info = None
        entry.destroy()

    def add_student(self):
        student = Student("Новий студент", self.next_record_id())
        self.history.do(AddStudentCommand(self.group, student))
        self.refresh(select=student)
        if self.on_change:
            self.on_change()
        return student

    def delete_selected(self):
        student = self.selected_student()
        if student is None:
            return False
        self.history.do(DeleteStudentCommand(self.group, student))
        self.refresh()
        if self.on_change:
            self.on_change()
        return True

    def undo(self):
        self.cancel_edit()
        command = self.history.undo()
        if command is not None:
            self.rebuild_columns()
            self.refresh()

    def next_record_id(self):
        number = len(self.group) + 1
        while self.group.find(str(number)) is not None:
            number += 1
        return str(number)

    def rename_subject_at(self, x):
        index = int(self.tree.identify_column(x)[1:]) - 1
        if index < 0 or index >= len(self.fields):
            return
        field = self.fields[index]
        if field in (NAME_FIELD, ID_FIELD) or field in READONLY_FIELDS:
            return                                  
        new_name = simpledialog.askstring(
            "Назва предмета", "Введіть нову назву предмета:",
            initialvalue=field, parent=self)
        if new_name is None or new_name.strip() == field:
            return
        try:
            self.history.do(RenameSubjectCommand(self.group, field, new_name))
        except ValueError as err:
            messagebox.showerror("Некоректне значення", str(err), parent=self)
            return
        self.rebuild_columns()
        self.refresh()
        if self.on_change:
            self.on_change()

    def sort_by(self, mode, descending):
        self.cancel_edit()
        self.history.do(SortCommand(self.group, mode, descending))
        self.refresh()
        if self.on_change:
            self.on_change()

    def on_heading_click(self, field):
        if field == NAME_FIELD:
            mode = SORT_NAME
        elif field in (AVG_FIELD, LABEL_FIELD):
            mode = SORT_AVERAGE
        else:
            return
        self.sort_desc[mode] = not self.sort_desc[mode]
        self.sort_by(mode, self.sort_desc[mode])