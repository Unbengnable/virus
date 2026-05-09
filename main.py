import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.main_menu import MainMenu

if __name__ == '__main__':
    app = MainMenu()
    app.run()
