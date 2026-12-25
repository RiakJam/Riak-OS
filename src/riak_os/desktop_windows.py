"""App windows contained entirely within the Riak desktop surface."""
import tkinter as tk


class AppWindow(tk.Frame):
    def __init__(self, desktop, title, width=870, height=545):
        super().__init__(desktop.root, bg="#cbd3dd", padx=1, pady=1)
        self.desktop = desktop
        self.title = title
        self.on_close = None
        self.minimized = False
        self.maximized = False
        self.width, self.height = width, height
        self.x, self.y = 44, 49
        self.saved = None
        self.chrome = tk.Frame(self, bg="#f5f7f9", height=34)
        self.chrome.pack(fill="x")
        self.chrome.pack_propagate(False)
        self.title_label = tk.Label(self.chrome, text=title, bg="#f5f7f9", fg="#334155",
                                    font=("Segoe UI", 10, "bold"))
        self.title_label.pack(side="left", padx=15)
        for text, action, color in [("×", self.close, "#667487"), ("□", self.toggle_maximize, "#667487"),
                                    ("−", self.minimize, "#667487")]:
            button = tk.Button(self.chrome, text=text, command=action, bg="#f5f7f9", fg=color,
                               activebackground="#e2e8f0", relief="flat", bd=0,
                               font=("Segoe UI", 15), width=3, cursor="hand2")
            button.pack(side="right", fill="y")
        for item in (self.chrome, self.title_label):
            item.bind("<ButtonPress-1>", self.start_drag)
            item.bind("<B1-Motion>", self.drag)
            item.bind("<Double-Button-1>", lambda event: self.toggle_maximize())
        self.content = tk.Frame(self, bg="#ffffff")
        self.content.pack(fill="both", expand=True)
        self.content.owner = self
        self.grip = tk.Label(self, text="◢", bg="#ffffff", fg="#cbd3dd", cursor="sizing")
        self.grip.place(relx=1, rely=1, anchor="se", width=17, height=17)
        self.grip.bind("<ButtonPress-1>", self.start_resize)
        self.grip.bind("<B1-Motion>", self.resize)
        self.bind("<Button-1>", lambda event: self.lift(), add=True)
        self.show()

    def show(self):
        self.minimized = False
        self.fit()
        self.lift()

    def fit(self):
        if self.minimized:
            return
        rw, rh = self.desktop.root.winfo_width(), self.desktop.root.winfo_height()
        if self.maximized:
            self.place(x=8, y=40, width=rw-16, height=max(300, rh-97))
        else:
            self.width = min(self.width, max(430, rw-38))
            self.height = min(self.height, max(320, rh-102))
            self.x = min(max(12, self.x), max(12, rw-self.width-12))
            self.y = min(max(40, self.y), max(40, rh-self.height-58))
            self.place(x=self.x, y=self.y, width=self.width, height=self.height)

    def start_drag(self, event):
        self.lift()
        self.drag_origin = (event.x_root, event.y_root, self.x, self.y)

    def drag(self, event):
        if self.maximized:
            return
        sx, sy, x, y = self.drag_origin
        self.x, self.y = x+event.x_root-sx, y+event.y_root-sy
        self.fit()

    def start_resize(self, event):
        self.resize_origin = (event.x_root, event.y_root, self.width, self.height)

    def resize(self, event):
        if self.maximized:
            return
        sx, sy, width, height = self.resize_origin
        self.width, self.height = max(430, width+event.x_root-sx), max(320, height+event.y_root-sy)
        self.fit()

    def toggle_maximize(self):
        self.maximized = not self.maximized
        self.fit()

    def minimize(self):
        self.minimized = True
        self.place_forget()

    def close(self):
        if self.on_close and self.on_close() is False:
            return
        self.destroy()
        self.desktop.home()
