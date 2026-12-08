MIN_GRADE = 0
MAX_GRADE = 100
PASS_MARK = 60        
GOOD_MARK = 75   

GRADE_SCALE = [
    (95, "Відмінно"),
    (85, "Дуже добре"),
    (75, "Добре"),
    (65, "Задовільно"),
    (60, "Достатньо"),
    (0, "Незадовільно"),
]

def grade_label(score):
    for lower, label in GRADE_SCALE:
        if score >= lower:
            return label
    return GRADE_SCALE[-1][1]

UA_ALPHABET = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
def name_key(name):
    key = []
    for ch in name.lower():
        index = UA_ALPHABET.find(ch)
        key.append(index if index >= 0 else (-1 if ch == " " else 100 + ord(ch)))
    return key

class Student:
    def __init__(self, name, record_id):
        self.name = name
        self.record_id = record_id
        self.grades = {}

    def set_grade(self, subject, value):
        if value is None or value == "":
            self.grades.pop(subject, None)
            return
        try:
            value = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"Бал має бути цілим числом, отримано: {value!r}")
        if not MIN_GRADE <= value <= MAX_GRADE:
            raise ValueError(f"Бал має бути від {MIN_GRADE} до {MAX_GRADE}")
        self.grades[subject] = value

    def get_grade(self, subject):
        return self.grades.get(subject)  
    
    def remove_subject(self, subject):
        self.grades.pop(subject, None)    

# --- розрахунки ---
    def average(self):
        if not self.grades:
            return None
        return sum(self.grades.values()) / len(self.grades)

    def debts(self):
        return sum(1 for g in self.grades.values() if g < PASS_MARK)

    def is_successful(self):
        return bool(self.grades) and self.debts() == 0

    def has_good_quality(self):
        return bool(self.grades) and min(self.grades.values()) >= GOOD_MARK

    def label(self):
        avg = self.average()
        return "-" if avg is None else grade_label(avg)

    def rename_subject(self, old, new):
        if old in self.grades:
            self.grades[new] = self.grades.pop(old)

class Group:
    def __init__(self, name="Група"):
        self.name = name
        self._students = []
        self._subjects = []

# --- предмети ---
    @property
    def subjects(self):
        return list(self._subjects)

    def add_subject(self, subject):
        if subject in self._subjects:
            raise ValueError(f"Предмет {subject} уже існує")
        self._subjects.append(subject)

    def rename_subject(self, old, new):
        new = new.strip()
        if not new:
            raise ValueError("Назва предмета не може бути порожньою")
        if new != old and new in self._subjects:
            raise ValueError(f"Предмет «{new}» уже існує")
        self._subjects[self._subjects.index(old)] = new
        for student in self._students:
            student.rename_subject(old, new)

    def remove_subject(self, subject):
        self._subjects.remove(subject)
        for s in self._students:
            s.remove_subject(subject)

# --- студенти ---
    def add(self, student, index=None):
        if self.find(student.record_id) is not None:
            raise ValueError(f"Студент із номером {student.record_id} уже є")
        if index is None:
            self._students.append(student)
        else:
            self._students.insert(index, student)

    def remove(self, record_id):
        student = self.find(record_id)
        if student is None:
            raise KeyError(record_id)
        self._students.remove(student)
        return student

    def find(self, record_id):
        for s in self._students:
            if s.record_id == record_id:
                return s
        return None

    def get_order(self):
        return list(self._students)

    def set_order(self, students):
        self._students = list(students)

    def sort_by_name(self, descending=False):
        self._students.sort(key=lambda s: name_key(s.name), reverse=descending)

    def sort_by_average(self, descending=True):
        rated = [s for s in self._students if s.average() is not None]
        unrated = [s for s in self._students if s.average() is None]
        rated.sort(key=lambda s: s.average(), reverse=descending)
        self._students = rated + unrated

    def __iter__(self):
        return iter(self._students)

    def __len__(self):
        return len(self._students)

    def __getitem__(self, index):
        return self._students[index]

   # --- розрахунки по групі ---
    def _with_grades(self):
        return [s for s in self._students if s.average() is not None]

    def average(self):
        avgs = [s.average() for s in self._with_grades()]
        return sum(avgs) / len(avgs) if avgs else None

    def success_rate(self):
        return self._percent(lambda s: s.is_successful())

    def quality_rate(self):
        return self._percent(lambda s: s.has_good_quality())

    def _percent(self, predicate):
        rated = self._with_grades()
        if not rated:
            return 0.0
        return 100.0 * sum(1 for s in rated if predicate(s)) / len(rated)

    def best(self):
        ranked = self.rating()
        return ranked[0] if ranked else None

    def worst(self):
        ranked = self.rating()
        return ranked[-1] if ranked else None

    def rating(self):
        return sorted(self._with_grades(), key=lambda s: s.average(), reverse=True)

    def subject_average(self, subject):
        grades = [s.get_grade(subject) for s in self._students
                  if s.get_grade(subject) is not None]
        return sum(grades) / len(grades) if grades else None

    def distribution(self):
        result = {label: 0 for _, label in GRADE_SCALE}
        for s in self._with_grades():
            result[s.label()] += 1
        return result