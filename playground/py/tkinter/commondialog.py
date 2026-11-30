class Dialog:
    command = None

    def __init__(self, master=None, **options):
        self.master, self.options = master, options

    def show(self, **options):
        return None
