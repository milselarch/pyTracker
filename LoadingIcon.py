import dkinter as dk

"""
python class should define single icon, pass from frame
class to pyTracker instance. frame class could call master
(which would be pyTracker) method to add icon, and the method
would redirect to menubar
"""


class LoadingIcon(object):
    def __init__(self, window):
        """
        widget made in response Frame, passed to menu?

        origin in this case would be widget that menu icon
        widget's activity response is directed to
        """
        self.innerButton = None
        self.pyTracker = window
        self.tagNames = None
        self.tagName = None
        self.loading = None
        self.menu = None

        self.readyColor = '#1b9eea'
        self.loadingColor = '#ff9b5d'

    def setstatus(self, loading):
        assert type(loading) is bool
        if loading == self.loading:
            return

        self.loading = loading
        if loading is True:
            self.innerButton.config(fg=self.loadingColor)
        else:
            self.innerButton.config(fg=self.readyColor)

    def load(self, menu):
        self.menu = menu

        self.innerButton = dk.Button(
            self.menu
            , font=('Anson', 14, 'bold'), fg=self.readyColor
            , highlightcolor='white', bg='white'
            , text='●'
        )

        self.innerButton.grid(
            row=100, column=self.menu.acquireColumn(self)
            , sticky='ns', padx=(0, 30)
        )

        self.tagNames = self.innerButton.tagNames
        self.tagName = self.innerButton.tagName
