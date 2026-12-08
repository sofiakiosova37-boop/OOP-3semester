import os
from abc import ABC, abstractmethod

from students import Group, Student

class FileFormatError(Exception):
    """Помилка формату файлу"""

class Storage(ABC):
    @abstractmethod
    def load(self, path) -> Group:
        """Відкрити групу"""
    @abstractmethod
    def save(self, group, path):
        """Зберегти групу"""

class TsvStorage(Storage):
    DELIMITER = "\t"
    FIXED_COLUMNS = ["ПІБ", "Залікова"]
    ENCODING = "utf-8-sig" 

    @staticmethod
    def _cell(value):
        return "" if value is None else str(value)

    def load(self, path):
        group = Group(os.path.splitext(os.path.basename(path))[0])
        with open(path, "r", encoding=self.ENCODING, newline="") as f:
            lines = f.read().splitlines()

        if not lines or not lines[0].strip():
            raise FileFormatError("Файл порожній: немає рядка з назвами стовпців")

        header = lines[0].split(self.DELIMITER)
        n_fixed = len(self.FIXED_COLUMNS)
        if len(header) < n_fixed:
            raise FileFormatError(
                f"Рядок 1: потрібно щонайменше {n_fixed} стовпці (ПІБ, Залікова)")

        subjects = [h.strip() for h in header[n_fixed:]]
        for subject in subjects:
            try:
                group.add_subject(subject)
            except ValueError as e:
                raise FileFormatError(f"Рядок 1: {e}")

        for number, line in enumerate(lines[1:], start=2):
            if not line.strip():
                continue                                    
            cells = line.split(self.DELIMITER)
            cells += [""] * (len(header) - len(cells))      
            student = Student(cells[0].strip(), cells[1].strip())
            try:
                for subject, value in zip(subjects, cells[n_fixed:]):
                    student.set_grade(subject, value.strip())
                group.add(student)
            except ValueError as e:
                raise FileFormatError(f"Рядок {number}: {e}")
        return group

    def save(self, group, path):
        with open(path, "w", encoding=self.ENCODING, newline="") as f:
            header = self.FIXED_COLUMNS + group.subjects
            f.write(self.DELIMITER.join(header) + "\n")
            for student in group:
                grades = [self._cell(student.get_grade(s)) for s in group.subjects]
                row = [student.name, student.record_id] + grades
                f.write(self.DELIMITER.join(row) + "\n")