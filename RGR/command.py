from abc import ABC, abstractmethod

from students import Group, Student

NAME_FIELD = "name"
ID_FIELD = "record_id"
SORT_NAME = "name"
SORT_AVERAGE = "average"

class Command(ABC):
    @property
    @abstractmethod
    def description(self) -> str:
        """Короткий опис для меню операцій"""
    @abstractmethod
    def execute(self):
        """Виконати операцію. Якщо дані некоректні видає ValueError."""
    @abstractmethod
    def undo(self):
        """Повернути дані назад"""

class EditCellCommand(Command):
    def __init__(self, group, student, field, new_value):
        self._group = group
        self._student = student
        self._field = field                
        self._new = new_value
        self._old = self._read()

    @property
    def description(self):
        return f"редагування комірки ({self._student.name}, {self._field})"

    def execute(self):
        self._write(self._new)

    def undo(self):
        self._write(self._old)

    def _read(self):
        if self._field == NAME_FIELD:
            return self._student.name
        if self._field == ID_FIELD:
            return self._student.record_id
        return self._student.get_grade(self._field)

    def _write(self, value):
        if self._field == NAME_FIELD:
            value = str(value).strip()
            if not value:
                raise ValueError("ПІБ не може бути порожнім")
            self._student.name = value
        elif self._field == ID_FIELD:
            value = str(value).strip()
            if not value:
                raise ValueError("Номер залікової не може бути порожнім")
            other = self._group.find(value)
            if other is not None and other is not self._student:
                raise ValueError(f"Студент із номером {value} уже є")
            self._student.record_id = value
        else:
            self._student.set_grade(self._field, value)

class AddStudentCommand(Command):
    def __init__(self, group, student):
        self._group = group
        self._student = student

    @property
    def description(self):
        return f"додавання студента {self._student.name}"

    def execute(self):
        self._group.add(self._student)

    def undo(self):
        self._group.remove(self._student.record_id)

class DeleteStudentCommand(Command):
    def __init__(self, group, student):
        self._group = group
        self._student = student
        self._index = None

    @property
    def description(self):
        return f"видалення студента {self._student.name}"

    def execute(self):
        self._index = list(self._group).index(self._student)
        self._group.remove(self._student.record_id)

    def undo(self):
        self._group.add(self._student, self._index)

class RenameSubjectCommand(Command):
    def __init__(self, group, old_name, new_name):
        self._group = group
        self._old = old_name
        self._new = new_name.strip()

    @property
    def description(self):
        return f"перейменування предмета {self._old}"

    def execute(self):
        self._group.rename_subject(self._old, self._new)

    def undo(self):
        self._group.rename_subject(self._new, self._old)

class SortCommand(Command):
    def __init__(self, group, mode, descending):
        self._group = group
        self._mode = mode                 
        self._descending = descending
        self._old_order = None

    @property
    def description(self):
        return "сортування за ПІБ" if self._mode == SORT_NAME else "сортування за балом"

    def execute(self):
        self._old_order = self._group.get_order()
        if self._mode == SORT_NAME:
            self._group.sort_by_name(self._descending)
        else:
            self._group.sort_by_average(self._descending)

    def undo(self):
        self._group.set_order(self._old_order)

class CommandHistory:
    def __init__(self, limit=100):
        self._stack = []
        self._limit = limit

    def do(self, command):
        command.execute()
        self._stack.append(command)
        if len(self._stack) > self._limit:
            self._stack.pop(0)

    def can_undo(self):
        return bool(self._stack)

    def undo_description(self):
        return self._stack[-1].description if self._stack else None

    def undo(self):
        if not self._stack:
            return None
        command = self._stack.pop()
        command.undo()
        return command

    def clear(self):
        self._stack.clear()