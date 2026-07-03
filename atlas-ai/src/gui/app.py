"""Application Tkinter minimale."""

import tkinter as tk


class AtlasApp(tk.Tk):
    """Fenêtre principale de l'application."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Atlas AI")
        self.geometry("600x400")
        self.label = tk.Label(self, text="Bienvenue dans Atlas AI")
        self.label.pack(expand=True)


if __name__ == "__main__":
    app = AtlasApp()
    app.mainloop()
