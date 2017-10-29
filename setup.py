from cx_Freeze import setup, Executable
import os

"""
build using python setup.py build
"""

PYTHON_INSTALL_DIR = os.path.dirname(os.path.dirname(os.__file__))
print(PYTHON_INSTALL_DIR)

os.environ['TCL_LIBRARY'] = os.path.join(PYTHON_INSTALL_DIR, 'tcl', 'tcl8.6')
os.environ['TK_LIBRARY'] = os.path.join(PYTHON_INSTALL_DIR, 'tcl', 'tk8.6')

#remove console
base = "Win32GUI"

executables = [Executable("pyTracker.pyw", base=base)]

packages = [
    "tkinter", "PIL",
    "dkinter", "grapher", "config", "history parser", "InfoBox",
    "menubar", "PlusFrame", "renderer"
]

options = {
    'build_exe': {
        'packages':packages,
        'include_files':[
            os.path.join(PYTHON_INSTALL_DIR, 'DLLs', 'tk86t.dll'),
            os.path.join(PYTHON_INSTALL_DIR, 'DLLs', 'tcl86t.dll'),
         ]
    },
}

setup(
    name = "pyTracker",
    options = options,
    version = "2.5.1",
    description = 'pyTracker with public option dental care slots',
    executables = executables
)