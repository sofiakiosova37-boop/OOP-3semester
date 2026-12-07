from abc import ABC, abstractmethod

from students import Group, Student

NAME_FIELD = "name"
ID_FIELD = "record_id"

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