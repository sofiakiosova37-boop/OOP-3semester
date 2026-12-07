import os
from abc import ABC, abstractmethod

from students import Group, Student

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