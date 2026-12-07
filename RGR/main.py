import sys
from window import MainWindow

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    MainWindow(path).run()

if __name__ == "__main__":
    main()