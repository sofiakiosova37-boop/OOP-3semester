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

class Student:
    def __init__(self, name, record_id):
        self.name = name
        self.record_id = record_id
        self.grades = {}

    def set_grade(self, subject, value):
        if value is None or value == "":
            self._grades.pop(subject, None)
            return
        try:
            value = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"Бал має бути цілим числом, отримано: {value!r}")
        if not MIN_GRADE <= value <= MAX_GRADE:
            raise ValueError(f"Бал має бути від {MIN_GRADE} до {MAX_GRADE}")
        self._grades[subject] = value

