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
        self.connected = False
        self.loading = None
        self.menu = None

        self.loading_connected_color = '#7cff5d'
        self.loading_disconnected_color = '#ffba5d'
        self.ready_connected_color = '#3eff5d'
        self.ready_disconnected_color = '#ff9b5d'

    def set_connected(self, connected):
        self.connected = connected

    def set_status(self, loading):
        assert type(loading) is bool
        if loading == self.loading:
            return

        self.loading = loading

        if loading is True:
            if self.connected:
                color = self.loading_connected_color
            else:
                color = self.loading_disconnected_color
        else:
            if self.connected:
                color = self.ready_connected_color
            else:
                color = self.ready_disconnected_color

        self.innerButton.config(fg=color)

    def load(self, menu):
        self.menu = menu

        self.innerButton = dk.Button(
            self.menu, font=('Anson', 14, 'bold'),
            fg=self.ready_connected_color,
            highlightcolor='white', bg='white',
            text='●'
        )

        self.innerButton.grid(
            row=100, column=self.menu.acquireColumn(self),
            sticky='ns', padx=(0, 30)
        )

        self.tagNames = self.innerButton.tagNames
        self.tagName = self.innerButton.tagName
