from cx_Freeze import setup, Executable
import os
import sys

import importlib
pyTracker = importlib.__import__('pyTracker')

"""
build using python setup.py build
"""

PYTHON_INSTALL_DIR = os.path.dirname(os.path.dirname(os.__file__))
print(PYTHON_INSTALL_DIR)

os.environ['TCL_LIBRARY'] = os.path.join(PYTHON_INSTALL_DIR, 'tcl', 'tcl8.6')
os.environ['TK_LIBRARY'] = os.path.join(PYTHON_INSTALL_DIR, 'tcl', 'tk8.6')

#remove console
base = "Win32GUI" if sys.platform == 'win32' else None
executables = [Executable("pyTracker.pyw", base=base)]

packages = [
    "tkinter", "PIL", "txtHistory", "History",
    "dkinter", "grapher", "config", "InfoBox",
    "menubar", "PlusFrame", "renderer", "pyyaml",
    "pymysql", "flask-jwt-extended", "overrides"
]

options = {
    'build_exe': {
        'packages':packages,
        'include_files': [
            os.path.join(PYTHON_INSTALL_DIR, 'DLLs', 'tk86t.dll'),
            os.path.join(PYTHON_INSTALL_DIR, 'DLLs', 'tcl86t.dll'),
         ]
    },
}

setup(
    name="pyTracker",
    options=options,
    version=f"{pyTracker.__VERSION__}",
    description='pyTracker',
    executables=executables,
    include_package_data=True
)