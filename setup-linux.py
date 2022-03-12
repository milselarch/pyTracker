import sys

from cx_Freeze import setup, Executable
# python3.6 setup-linux.py build
# python3.6 setup-linux.py build_exe

import version


def wrap(filename):
    return (f'lib/{filename}',) * 2


# Dependencies are automatically detected, but some modules need help.
buildOptions = dict(
    includes=["idna.idnadata"],
    packages=[
        "tkinter", "PIL", "TxtHistory", "History",
        "dkinter", "grapher", "config", "InfoBox",
        'SettingsBox', 'Accumulator', 'CmdTypes',
        "menubar", "PlusFrame", "renderer",
        "overrides",
        'email', 'TimeDay', 'TimeSlot', 'Transaction',
        'HistDeque', 'LoadingIcon', 'Hashable',
        'ThreadedHist'
    ],
    excludes=[
        'libjpeg.so.9.4.0',
        'libjpeg.so.8.2.0',
        'libcrypto.so.1.0.0',
        'libcrypto.so.10',
        'libgssapi_krb5.so.2',
        'libk5crypto.so.3',
        'libkeyutils.so.1',
        'matplotlib',
        'numpy'
    ],

    # We can list binary includes here if our target environment is missing them.
    bin_includes=[
    ],
    include_files=[
        ('icon.png', 'icon.png'),
        ('lib/config.example.yml', 'data/config.example.yml'),
        ('todo.yml', 'profiles/todo.yml'),
        wrap('libssl.so.1.1'),
        wrap('libssl3.so'),
        wrap('libjpeg-ba7bf5af.so.9.4.0'),
        wrap('libjpeg-3b10b538.so.9.3.0'),
        wrap('libjpeg-183418da.so.9.4.0'),
        wrap('libopenjp2-b3d7668a.so.2.3.1'),
        wrap('libz-a147dcb0.so.1.2.3'),
        wrap('libtiff-bd1961ca.so.5.5.0')
    ]
)

executables = [
    Executable(
        'pyTracker.py',
        base=None,
        targetName='pyTracker',
    )
]

setup(
    name='pyTracker',
    version=f'{version.__VERSION__}',
    description='pyTracker',
    options=dict(build_exe=buildOptions),
    install_requires=[
        'pyyaml', 'flask-jwt-extended'
    ],
    executables=executables
)