"""A native, windowed design preview of the Riak desktop."""
from datetime import datetime
from pathlib import Path
import os
import queue
import re
import traceback
import tkinter as tk
from tkinter import messagebox, ttk

from .paths import workspace_root
from .native_apps import NativeApps, prepare_icons
from .sandbox import Sandbox, calculate, lab_directory
from .embedded import BashSession, load_preferences, save_preferences
from .desktop_windows import AppWindow
from .diagnostics import host_profile

BG = "#f3f4f6"
PANEL = "#ffffff"
INK = "#202938"
MUTED = "#667487"
ACCENT = "#2563eb"
BRAND = "Rk~O"


class Desktop:
    def __init__(self, root):
        self.root = root
        self.workspace = workspace_root()
        self.lab = lab_directory(self.workspace)
        root.report_callback_exception = self.callback_error
        self.files = Sandbox(self.lab / "preview-files")
        self.preferences = load_preferences(self.lab)
        self.sessions = []
        self.icons = {}
        for path in prepare_icons(workspace_root()).glob("*.png"):
            try:
                self.icons[path.stem] = tk.PhotoImage(file=str(path))
            except tk.TclError:
                pass
        root.title(f"{BRAND} | Riak OS Desktop")
        width = min(1180, root.winfo_screenwidth() - 64)
        height = min(780, root.winfo_screenheight() - 112)
        root.geometry(f"{width}x{height}+24+24")
        root.minsize(800, 520)
        root.configure(bg="#252d38")
        self.windows = {}
        self.accent = self.preferences["palette"]
        self.redraw_job = None
        self.launcher = None
        self.toast_job = None
        self.recent = []
        self.applications = [
            ("files", "Files", "Browse your folders", "folder", self.file_browser),
            ("notes", "Notes", "Write and save documents", "note", self.notes),
            ("calculator", "Calculator", "Calculate with real arithmetic", "calc", self.calculator),
            ("terminal", "Terminal", "Persistent Bash command shell", "bash", self.terminal),
            ("monitor", "System Monitor", "Live memory and disk resources", "task_manager", self.system_monitor),
            ("settings", "Settings", "Appearance, clock, and system information", "settings", self.settings),
        ]
        self.canvas = tk.Canvas(root, highlightthickness=0, bg="#181c35")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self.resize)
        root.bind("<Escape>", self.escape)
        root.bind("<F11>", self.fullscreen)
        root.bind("<Control-space>", lambda event: self.menu())
        root.bind_all("<Button-1>", self.raise_app, add=True)
        root.protocol("WM_DELETE_WINDOW", self.shutdown)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=INK,
                        rowheight=30, borderwidth=0, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background="#f3f5f7", foreground=MUTED,
                        relief="flat", font=("Segoe UI", 9))
        style.map("Treeview", background=[("selected", "#e5efff")], foreground=[("selected", INK)])
        self.home()
        self.tick()

    def callback_error(self, kind, value, trace):
        with (self.lab / "desktop-errors.log").open("a", encoding="utf-8") as output:
            traceback.print_exception(kind, value, trace, file=output)

    def raise_app(self, event):
        widget = event.widget
        while widget is not None:
            if isinstance(widget, AppWindow):
                if widget.winfo_exists():
                    widget.lift()
                return
            widget = getattr(widget, "master", None)

    def fullscreen(self, event=None):
        self.root.attributes("-fullscreen", not self.root.attributes("-fullscreen"))

    def escape(self, event=None):
        self.close_menu()
        self.root.attributes("-fullscreen", False)

    def launch(self, app):
        for key, _, _, _, action in self.applications:
            if key == app:
                action()
                return
        raise ValueError("Application is not part of the Riak desktop")

    def shutdown(self):
        for win in list(self.windows.values()):
            if win.winfo_exists() and win.on_close and win.on_close() is False:
                return
        for session in self.sessions:
            session.close()
        self.root.destroy()

    def button(self, parent, text, command):
        button = tk.Button(parent, text=text, command=command, bg="#f3f5f7", fg=INK,
                           activebackground="#e4e9ef", activeforeground=INK, relief="flat", bd=0,
                           font=("Segoe UI", 10), padx=12, pady=7, cursor="hand2")
        button.bind("<Enter>", lambda event: button.config(bg="#e4e9ef"))
        button.bind("<Leave>", lambda event: button.config(bg="#f3f5f7"))
        return button

    def resize(self, event):
        if self.redraw_job:
            self.root.after_cancel(self.redraw_job)
        self.redraw_job = self.root.after(70, self.home)

    def tick(self):
        now = datetime.now()
        clock = "%H:%M" if self.preferences["clock_24h"] else "%I:%M %p"
        if self.preferences["show_seconds"]:
            clock = "%H:%M:%S" if self.preferences["clock_24h"] else "%I:%M:%S %p"
        self.canvas.itemconfigure("time", text=now.strftime(clock))
        self.canvas.itemconfigure("date", text=now.strftime("%d %b %Y"))
        self.canvas.itemconfigure("status-time", text=now.strftime("%a %d %b    " + clock))
        self.root.after(1000, self.tick)

    def home(self):
        self.redraw_job = None
        c = self.canvas
        c.delete("all")
        w,h=max(c.winfo_width(),800),max(c.winfo_height(),520)
        backgrounds={"graphite":"#252d38","navy":"#1e3048","slate":"#394650"}
        background=backgrounds.get(self.accent,"#252d38")
        c.configure(bg=background)
        c.create_rectangle(0,0,w,34,fill="#1b222c",outline="")
        self.draw_logo(18,9,.43,"#e8edf4")
        c.create_text(90,17,text="Riak Desktop",anchor="w",fill="#aeb9c8",font=("Segoe UI",9))
        c.create_text(w-18,17,text="F11  Full screen",anchor="e",fill="#aeb9c8",font=("Segoe UI",9),tags="fullscreen")
        c.tag_bind("fullscreen","<Button-1>",self.fullscreen)
        self.shortcut(55,88,"Files","folder",self.file_browser,"#e8b34c")
        self.shortcut(55,185,"Notes","note",self.notes,"#64748b")
        y=h-51
        c.create_rectangle(0,y,w,h,fill="#f3f5f7",outline="")
        c.create_line(0,y,w,y,fill="#d6dde5")
        apps=[("Apps","grid",self.menu),("Files","folder",self.file_browser),
              ("Notes","note",self.notes),("Terminal","bash",self.terminal),
              ("Calculator","calc",self.calculator),("Settings","settings",self.settings),
              ("Monitor","task_manager",self.system_monitor)]
        for index,(name,icon,action) in enumerate(apps):
            cx=43 if index==0 else 111+(index-1)*54
            tag="dock-"+name
            c.create_rectangle(cx-24,y+3,cx+24,h-3,fill="#f3f5f7",outline="",tags=(tag,tag+"-tile"))
            self.draw_icon(cx,y+25,icon,"#334155",tag)
            c.tag_bind(tag,"<Button-1>",lambda event,command=action:command())
            c.tag_bind(tag,"<Enter>",lambda event,tile=tag+"-tile",label=name:self.hover(tile,label,True))
            c.tag_bind(tag,"<Leave>",lambda event,tile=tag+"-tile",label=name:self.hover(tile,label,False))
            titles={"Monitor":"System Monitor","Terminal":"Terminal / Bash"}
            prefix=titles.get(name,name)
            if any(window.winfo_exists() and window.title.startswith(prefix) for window in self.windows.values()):
                c.create_line(cx-10,h-3,cx+10,h-3,fill=ACCENT,width=2)
        c.create_line(78,y+12,78,h-12,fill="#d6dde5")
        c.create_text(w-16,y+16,text=datetime.now().strftime("%H:%M"),fill=INK,anchor="e",
                      font=("Segoe UI",10),tags="time")
        c.create_text(w-16,y+35,text=datetime.now().strftime("%d %b %Y"),fill=MUTED,anchor="e",
                      font=("Segoe UI",8),tags="date")
        c.create_text(w/2,h-67,text="",fill="#e2e8f0",font=("Segoe UI",10),tags="tooltip")
        for window in self.windows.values():
            if window.winfo_exists():
                window.fit()

    def draw_logo(self, x, y, scale, color, tag=(), canvas=None):
        c = canvas or self.canvas
        def line(points, smooth=False):
            coords = []
            for px, py in points:
                coords.extend((x+px*scale, y+py*scale))
            c.create_line(*coords, fill=color, width=max(1.8, 3.8*scale),
                          capstyle="round", joinstyle="round", smooth=smooth, tags=tag)
        line([(2,35),(2,2),(16,2),(24,7),(24,15),(16,20),(2,20)])
        line([(14,20),(26,35)])
        line([(38,2),(38,35)])
        line([(54,11),(38,25)])
        line([(44,20),(56,35)])
        line([(66,22),(72,12),(81,29),(88,19)], smooth=True)
        c.create_oval(x+98*scale,y+2*scale,x+126*scale,y+35*scale,
                      outline=color,width=max(1.8,3.8*scale),tags=tag)

    def hover(self, tile, name, inside):
        self.canvas.config(cursor="hand2" if inside else "")
        self.canvas.itemconfigure(tile, fill="#e1e7ee" if inside else "#f3f5f7")
        self.canvas.itemconfigure("tooltip", text=name if inside else "")

    def round_rect(self, x1, y1, x2, y2, radius, color, tags=()):
        return self.canvas.create_polygon(x1+radius,y1,x2-radius,y1,x2,y1,x2,y1+radius,
            x2,y2-radius,x2,y2,x2-radius,y2,x1+radius,y2,x1,y2,x1,y2-radius,
            x1,y1+radius,x1,y1, smooth=True, splinesteps=24, fill=color, outline="", tags=tags)

    def draw_icon(self, x, y, kind, color, tag):
        c = self.canvas
        if kind in self.icons:
            c.create_image(x, y, image=self.icons[kind], tags=tag)
            return
        if kind == "folder":
            c.create_polygon(x-18,y-12,x-5,y-12,x,y-7,x+18,y-7,x+18,y+14,x-18,y+14,
                             fill=color, outline="", tags=tag)
            c.create_rectangle(x-18,y-3,x+18,y+14, fill="#f2cd88", outline="", tags=tag)
        elif kind == "note":
            c.create_rectangle(x-14,y-18,x+14,y+18, fill="#f4efff", outline=color, width=2, tags=tag)
            c.create_rectangle(x-14,y-18,x+14,y-10, fill=color, outline="", tags=tag)
            for yy in (-2,5,12):
                c.create_line(x-8,y+yy,x+7,y+yy,fill=color,width=2,tags=tag)
        elif kind == "grid":
            self.draw_logo(x-25,y-8,.4,color,tag)
        elif kind == "calc":
            self.round_rect(x-14,y-19,x+14,y+19,5,color,tags=tag)
            c.create_rectangle(x-9,y-13,x+9,y-5,fill="#dcebee",outline="",tags=tag)
            for xx in (-7,0,7):
                for yy in (2,10):
                    c.create_oval(x+xx-2,y+yy-2,x+xx+2,y+yy+2,fill="white",outline="",tags=tag)
        else:
            for angle in range(0,360,45):
                import math
                dx,dy=math.cos(math.radians(angle)),math.sin(math.radians(angle))
                c.create_line(x+dx*10,y+dy*10,x+dx*20,y+dy*20,fill=color,width=5,tags=tag)
            c.create_oval(x-14,y-14,x+14,y+14,fill=color,outline="",tags=tag)
            c.create_oval(x-6,y-6,x+6,y+6,fill="#f1eff8",outline="",tags=tag)

    def shortcut(self, x, y, name, icon, action, color):
        tag="shortcut-"+name
        self.canvas.create_rectangle(x-30,y-28,x+30,y+47,fill=self.canvas.cget("bg"),outline="",tags=tag)
        self.draw_icon(x,y,icon,color,tag)
        self.canvas.create_text(x,y+45,text=name,fill="#edf2f7",font=("Segoe UI",10),tags=tag)
        self.canvas.tag_bind(tag,"<Button-1>",lambda event: action())
        self.canvas.tag_bind(tag,"<Enter>",lambda event:self.canvas.config(cursor="hand2"))
        self.canvas.tag_bind(tag,"<Leave>",lambda event:self.canvas.config(cursor=""))

    def close_menu(self):
        if self.launcher and self.launcher.winfo_exists():
            self.launcher.destroy()
        self.launcher = None

    def window(self, title, key=None):
        key = key or title
        existing = self.windows.get(key)
        if existing is not None and existing.winfo_exists():
            existing.show()
            return None
        win = AppWindow(self, title)
        self.windows[key] = win
        self.home()
        return win.content

    def menu(self):
        if self.launcher and self.launcher.winfo_exists():
            self.close_menu()
            return
        panel = self.launcher = tk.Frame(self.root, bg=PANEL, highlightbackground="#d9e0e8", highlightthickness=1)
        height = min(438, self.root.winfo_height()-130)
        panel.place(x=10, rely=1, y=-58, anchor="sw", width=610, height=height)
        heading = tk.Frame(panel, bg=PANEL)
        heading.pack(fill="x", padx=25, pady=(20,14))
        mark = tk.Canvas(heading, width=85, height=28, bg=PANEL, highlightthickness=0)
        mark.pack(side="left", padx=(0, 12))
        self.draw_logo(1, 2, .65, ACCENT, canvas=mark)
        tk.Label(heading, text="Applications", bg=PANEL, fg=INK,
                 font=("Segoe UI",18,"bold")).pack(side="left")
        tk.Label(heading, text="Local workspace", bg=PANEL, fg=MUTED,
                 font=("Segoe UI",10)).pack(side="right")
        search_frame = tk.Frame(panel, bg="#f1f4f7", padx=13, pady=9)
        search_frame.pack(fill="x", padx=25, pady=(0,12))
        tk.Label(search_frame, text="Search", bg="#f1f4f7", fg=MUTED,
                 font=("Segoe UI",10)).pack(side="left", padx=(0,12))
        query = tk.StringVar()
        search = tk.Entry(search_frame, textvariable=query, bg="#f1f4f7", fg=INK,
                          insertbackground=ACCENT, relief="flat", font=("Segoe UI",12))
        search.pack(side="left", fill="x", expand=True)
        footer = tk.Frame(panel, bg="#f7f9fb")
        footer.pack(side="bottom", fill="x")
        tk.Label(footer, text=BRAND + "  /  Riak workspace", bg="#f7f9fb", fg=MUTED,
                 font=("Segoe UI",9)).pack(side="left", padx=25, pady=15)
        self.button(footer,"Exit preview",self.shutdown).pack(side="right",padx=12,pady=5)
        grid = tk.Frame(panel,bg=PANEL)
        grid.pack(fill="both",expand=True,padx=19,pady=(0,6))
        def render(*_):
            for widget in grid.winfo_children():
                widget.destroy()
            matches = [item for item in self.applications if query.get().casefold() in (item[1]+item[2]).casefold()]
            for index, (_, name, detail, icon, action) in enumerate(matches):
                def open_app(command=action):
                    self.close_menu()
                    command()
                tile = tk.Button(grid, text=name, image=self.icons.get(icon, ""), compound="top",
                                 command=open_app, bg=PANEL, fg=INK, activebackground="#edf2f7",
                                 activeforeground=INK, relief="flat", bd=0, cursor="hand2",
                                 font=("Segoe UI",10), padx=6, pady=10)
                tile.grid(row=index//4,column=index%4,sticky="nsew",padx=3,pady=2)
                tile.bind("<Enter>",lambda event,b=tile:b.config(bg="#f1f4f7"))
                tile.bind("<Leave>",lambda event,b=tile:b.config(bg=PANEL))
            if not matches:
                tk.Label(grid,text="No applications found",bg=PANEL,fg=MUTED,
                         font=("Segoe UI",11)).pack(pady=20)
            for column in range(4):
                grid.columnconfigure(column,weight=1,uniform="apps")
        query.trace_add("write",render)
        render()
        search.focus_set()
        search.bind("<Return>",lambda event: self.open_search(query.get()))

    def open_search(self, query):
        matches = [item for item in self.applications if query.casefold() in (item[1]+item[2]).casefold()]
        if matches:
            self.close_menu()
            matches[0][4]()

    def notes(self, path=None):
        path = Path(path) if path else self.files.path("Notes.txt")
        try:
            if path.exists() and path.stat().st_size > 1024*1024:
                raise ValueError("Notes opens text files up to 1 MB.")
            initial = path.read_text(encoding="utf-8") if path.exists() else ""
        except (OSError, ValueError, UnicodeError) as error:
            self.notice("Notes", str(error))
            return
        editable = path.resolve().is_relative_to(self.workspace.resolve())
        win = self.window("Notes / " + path.name, key="note:"+str(path.resolve()))
        if win is None:
            return
        bar = tk.Frame(win, bg="#f6f8fa")
        bar.pack(fill="x")
        tk.Label(bar,text=path.name + ("" if editable else "  /  Read only"),bg="#f6f8fa",fg=MUTED,
                 font=("Segoe UI",10)).pack(side="left",padx=18,pady=12)
        editor = tk.Text(win,bg=PANEL,fg=INK,insertbackground=ACCENT,relief="flat",undo=True,
                         font=("Consolas",11),padx=20,pady=16,wrap="word")
        editor.pack(fill="both",expand=True)
        editor.insert("1.0",initial)
        saved = [initial]
        status = tk.Label(win,text="Saved in Riak workspace" if editable else "Outside workspace: viewing only",
                          bg="#f6f8fa",fg=MUTED,anchor="w",padx=18,pady=8)
        status.pack(fill="x")
        if not editable:
            editor.config(state="disabled")
        def save():
            if not editable:
                return False
            try:
                relative = path.resolve().relative_to(self.workspace.resolve()).as_posix()
                text = editor.get("1.0","end-1c")
                Sandbox(self.workspace).write_text(relative,text)
                saved[0]=text
                status.config(text="Saved / " + path.name)
                return True
            except (OSError,ValueError) as error:
                status.config(text=str(error))
                return False
        def close():
            if editable and editor.get("1.0","end-1c") != saved[0]:
                choice=messagebox.askyesnocancel("Unsaved note","Save changes to " + path.name + "?",parent=self.root)
                if choice is None:
                    return False
                if choice:
                    return save()
            return True
        win.owner.on_close=close
        if editable:
            self.button(bar,"Save",save).pack(side="right",padx=12,pady=5)
            editor.bind("<Control-s>",lambda event: save())
        editor.focus_set()

    def notice(self,title,text):
        win=self.window(title)
        if win is not None:
            tk.Label(win,text=text,bg=PANEL,fg=INK,font=("Segoe UI",12),wraplength=560,
                     justify="left").pack(anchor="w",padx=25,pady=25)

    def open_file(self,path):
        if path.suffix.lower() in (".png",".gif"):
            win=self.window("Image / "+path.name,key="image:"+str(path))
            if win is None:
                return
            try:
                image=tk.PhotoImage(file=str(path))
                factor=max(1,(image.width()+629)//630,(image.height()+329)//330)
                win.image=image.subsample(factor)
                tk.Label(win,image=win.image,bg=PANEL).pack(fill="both",expand=True)
            except tk.TclError as error:
                tk.Label(win,text=str(error),bg=PANEL,fg=INK).pack(pady=20)
        elif path.suffix.lower() in (".txt",".md",".json",".yaml",".yml",".py",".toml",".csv",
                                     ".log",".ini",".cfg",".html",".css",".js",".ts",".svg",".xml",
                                     ".rst",".ps1",".cmd",".sh",""):
            self.notes(path)
        else:
            self.notice("File information / "+path.name,
                        f"{path.name}\n{path.stat().st_size:,} bytes\n\nNo built-in viewer for this file type yet.")

    def file_browser(self):
        win=self.window("Files")
        if win is None:
            return
        bar=tk.Frame(win,bg="#f6f8fa")
        bar.pack(fill="x")
        current=[self.files.root]
        address=tk.StringVar(value=str(current[0]))
        body=tk.Frame(win,bg=PANEL)
        body.pack(fill="both",expand=True)
        side=tk.Frame(body,bg="#f6f8fa",width=150)
        side.pack(side="left",fill="y")
        side.pack_propagate(False)
        table_frame=tk.Frame(body,bg=PANEL)
        table_frame.pack(side="left",fill="both",expand=True)
        tree=ttk.Treeview(table_frame,columns=("size","modified"),show="tree headings",selectmode="browse")
        tree.heading("#0",text="Name",anchor="w")
        tree.heading("size",text="Size",anchor="e")
        tree.heading("modified",text="Modified",anchor="w")
        tree.column("#0",width=250,minwidth=120)
        tree.column("size",width=75,minwidth=50,anchor="e",stretch=False)
        tree.column("modified",width=115,minwidth=85,stretch=False)
        scroll=ttk.Scrollbar(table_frame,orient="vertical",command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        tree.pack(fill="both",expand=True)
        status=tk.Label(win,text="",bg="#f6f8fa",fg=MUTED,anchor="w",padx=16,pady=7)
        status.pack(fill="x")
        entries={}
        def load(folder):
            try:
                folder=Path(folder).expanduser().resolve()
                children=sorted(folder.iterdir(),key=lambda item:(not item.is_dir(),item.name.casefold()))
                rows=[]
                for item in children:
                    try:
                        info=item.stat()
                        rows.append((item,"" if item.is_dir() else f"{info.st_size:,}",
                                     datetime.fromtimestamp(info.st_mtime).strftime("%d %b %Y")))
                    except OSError:
                        continue
            except OSError as error:
                status.config(text=str(error))
                return
            tree.delete(*tree.get_children())
            entries.clear()
            for index,(item,size,modified) in enumerate(rows):
                key=str(index)
                entries[key]=item
                tree.insert("","end",iid=key,text=("  /  " if item.is_dir() else "      ")+item.name,
                            values=(size,modified))
            current[0]=folder
            address.set(str(folder))
            status.config(text=f"{len(rows)} items / Double-click a folder or supported file")
        self.button(bar,"Up",lambda:load(current[0].parent)).pack(side="left",padx=6,pady=6)
        entry=tk.Entry(bar,textvariable=address,bg=PANEL,fg=INK,relief="flat",font=("Segoe UI",10))
        entry.pack(side="left",fill="x",expand=True,ipady=9,padx=4)
        entry.bind("<Return>",lambda event:load(address.get()))
        self.button(bar,"Go",lambda:load(address.get())).pack(side="right",padx=6,pady=6)
        for name,folder in [("Riak files",self.files.root),("Workspace",self.workspace),("Home",Path.home()),
                            ("Documents",Path.home()/"Documents"),("Downloads",Path.home()/"Downloads"),
                            ("Pictures",Path.home()/"Pictures")]:
            if folder.is_dir():
                self.button(side,name,lambda value=folder:load(value)).pack(fill="x",padx=8,pady=4)
        def activate(event):
            item=entries.get(tree.focus())
            if item:
                if item.is_dir():
                    load(item)
                else:
                    try:
                        self.open_file(item)
                    except OSError as error:
                        status.config(text=str(error))
        tree.bind("<Double-1>",activate)
        load(current[0])

    def calculator(self):
        win=self.window("Calculator")
        if win is None:
            return
        expression=tk.StringVar()
        result=tk.StringVar(value="0")
        tk.Label(win,textvariable=result,bg=PANEL,fg=INK,anchor="e",
                 font=("Segoe UI Light",32)).pack(fill="x",padx=25,pady=(12,4))
        entry=tk.Entry(win,textvariable=expression,bg="#f6f8fa",fg=INK,relief="flat",
                       font=("Consolas",15),justify="right")
        entry.pack(fill="x",padx=25,ipady=9,pady=(0,10))
        def solve():
            try:
                value=calculate(expression.get())
                result.set(str(value))
            except (ValueError,SyntaxError,ArithmeticError):
                result.set("Check expression")
        grid=tk.Frame(win,bg=PANEL)
        grid.pack(fill="both",expand=True,padx=20,pady=(0,12))
        for row,keys in enumerate((("7","8","9","/"),("4","5","6","*"),("1","2","3","-"),("C","0",".","+"))):
            for col,key in enumerate(keys):
                def press(value=key):
                    expression.set("" if value=="C" else expression.get()+value)
                self.button(grid,key,press).grid(row=row,column=col,sticky="nsew",padx=3,pady=3)
            grid.rowconfigure(row,weight=1)
        for col in range(4):
            grid.columnconfigure(col,weight=1)
        self.button(grid,"=",solve).grid(row=4,column=0,columnspan=4,sticky="ew",padx=3,pady=3)
        entry.bind("<Return>",lambda event:solve())

    def terminal(self):
        win=self.window("Terminal / Bash")
        if win is None:
            return
        win.configure(bg="#141723")
        output=tk.Text(win,bg="#141723",fg="#dce4ef",insertbackground="#a88eeb",relief="flat",
                       font=("Consolas",11),padx=18,pady=14,wrap="word",state="disabled")
        output.pack(fill="both",expand=True)
        def append(text):
            output.config(state="normal")
            output.insert("end",re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]","",text))
            if int(output.index("end-1c").split(".")[0])>5000:
                output.delete("1.0","1000.0")
            output.see("end")
            output.config(state="disabled")
        append("Rk~O / Bash\nReal Git Bash shell running on Windows.\n"
               "Command-shell mode: full-screen TTY apps are not supported yet.\n"
               "Try: pwd, ls -la, cd, echo, grep\n\n")
        try:
            bash=NativeApps(self.workspace).git_home()/"usr/bin/bash.exe"
            session=BashSession(bash,self.workspace)
        except OSError as error:
            append(str(error))
            return
        self.sessions.append(session)
        command=tk.StringVar()
        row=tk.Frame(win,bg="#202536",padx=14,pady=9)
        row.pack(fill="x")
        tk.Label(row,text="$",bg="#202536",fg="#b6eece",font=("Consolas",13)).pack(side="left",padx=(0,10))
        entry=tk.Entry(row,textvariable=command,bg="#202536",fg="#edf1f7",insertbackground="white",
                       relief="flat",font=("Consolas",12))
        entry.pack(side="left",fill="x",expand=True)
        history=[]
        position=[0]
        def send(event=None):
            text=command.get()
            if not text.strip():
                return "break"
            if text.strip()=="clear":
                output.config(state="normal")
                output.delete("1.0","end")
                output.config(state="disabled")
            else:
                append("$ "+text+"\n")
                try:
                    session.send(text)
                except (OSError,ValueError) as error:
                    append(str(error)+"\n")
            history.append(text)
            position[0]=len(history)
            command.set("")
            return "break"
        def previous(event):
            if history:
                position[0]=max(0,position[0]-1)
                command.set(history[position[0]])
            return "break"
        entry.bind("<Return>",send)
        entry.bind("<Up>",previous)
        self.button(row,"Run",send).pack(side="right",padx=(8,0))
        def poll():
            if not win.winfo_exists():
                return
            for _ in range(100):
                try:
                    text=session.output.get_nowait()
                except queue.Empty:
                    break
                if text is None:
                    append("\n[Bash session ended]\n")
                    entry.config(state="disabled")
                    return
                append(text)
            win.after(75,poll)
        def close():
            session.close()
            if session in self.sessions:
                self.sessions.remove(session)
            return True
        win.owner.on_close=close
        poll()
        entry.focus_set()

    def settings(self):
        win=self.window("Settings")
        if win is None:
            return
        navigation=tk.Frame(win,bg="#f6f8fa",width=150)
        navigation.pack(side="left",fill="y")
        navigation.pack_propagate(False)
        page=tk.Frame(win,bg=PANEL)
        page.pack(side="left",fill="both",expand=True,padx=20,pady=18)
        def clear(title):
            for widget in page.winfo_children():
                widget.destroy()
            tk.Label(page,text=title,bg=PANEL,fg=INK,font=("Segoe UI",20,"bold")).pack(anchor="w",pady=(0,15))
        def persist():
            try:
                save_preferences(self.lab,self.preferences)
                self.home()
            except OSError as error:
                self.notice("Settings error",str(error))
        def appearance():
            clear("Appearance")
            tk.Label(page,text="Choose your desktop palette",bg=PANEL,fg=MUTED,
                     font=("Segoe UI",11)).pack(anchor="w",pady=(0,12))
            for title,key,color in [("Dusk / Violet","violet","#7a6a96"),("Tide / Ocean","ocean","#4d828b"),
                                    ("Bloom / Rose","rose","#956d8b")]:
                def choose(value=key):
                    self.accent=value
                    self.preferences["palette"]=value
                    persist()
                button=self.button(page,title,choose)
                button.configure(bg=color,fg="white",activeforeground=INK)
                button.bind("<Enter>",lambda event,b=button:b.config(bg="#e8e0f4",fg=INK))
                button.bind("<Leave>",lambda event,b=button,c=color:b.config(bg=c,fg="white"))
                button.pack(fill="x",pady=5)
            tk.Label(page,text="Changes are saved automatically.",bg=PANEL,fg=MUTED,
                     font=("Segoe UI",10)).pack(anchor="w",pady=16)
        def clock():
            clear("Date & clock")
            for title,key in [("Use 24-hour clock","clock_24h"),("Show seconds","show_seconds")]:
                value=tk.BooleanVar(value=self.preferences[key])
                def change(setting=key,variable=value):
                    self.preferences[setting]=variable.get()
                    persist()
                tk.Checkbutton(page,text=title,variable=value,command=change,bg=PANEL,fg=INK,
                               activebackground=PANEL,font=("Segoe UI",12)).pack(anchor="w",pady=10)
            tk.Label(page,text="The desktop clock follows your computer's time.",bg=PANEL,fg=MUTED,
                     font=("Segoe UI",10),wraplength=380).pack(anchor="w",pady=14)
        def about():
            clear("About Riak")
            logo=tk.Canvas(page,width=205,height=72,bg=PANEL,highlightthickness=0)
            logo.pack(anchor="w",pady=10)
            self.draw_logo(3,3,1.5,ACCENT,canvas=logo)
            info=host_profile(self.workspace)
            tk.Label(page,text=f"Riak OS / Desktop prototype\n\n"
                     f"Host: {info['system']} / {info['architecture']}\n"
                     f"RAM: {info['ram_gb']} GB / CPU threads: {info['cpu_threads']}\n\n"
                     "Built-in apps run inside this desktop.\n"
                     "Bash runs on Windows, not a Linux kernel.\n"
                     "Hardware controls and a full web browser are not integrated yet.",
                     bg=PANEL,fg=MUTED,font=("Segoe UI",10),justify="left",wraplength=430).pack(anchor="w")
        for title,action in [("Appearance",appearance),("Date & clock",clock),("About Riak",about)]:
            self.button(navigation,title,action).pack(fill="x",padx=8,pady=6)
        appearance()

    def system_monitor(self):
        win=self.window("System Monitor")
        if win is None:
            return
        tk.Label(win,text="System resources",bg=PANEL,fg=INK,font=("Segoe UI",22,"bold")).pack(anchor="w",padx=25,pady=18)
        info=tk.Label(win,bg=PANEL,fg=INK,font=("Consolas",13),justify="left",anchor="w")
        info.pack(fill="x",padx=25,pady=15)
        tk.Label(win,text="Live host measurements / refreshed every 3 seconds",bg=PANEL,fg=MUTED,
                 font=("Segoe UI",10)).pack(anchor="w",padx=25,pady=12)
        def refresh():
            if not win.winfo_exists():
                return
            profile=host_profile(self.workspace)
            info.config(text=f"Memory installed    {profile['ram_gb']} GB\n"
                        f"Memory available    {profile['available_ram_mb']} MB\n"
                        f"Free workspace disk {profile['free_disk_gb']} GB\n"
                        f"CPU threads         {profile['cpu_threads']}\n"
                        f"Bash sessions       {len(self.sessions)}")
            win.after(3000,refresh)
        refresh()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Rk~O desktop preview")
    parser.add_argument("--open", choices=("files", "notes", "calculator", "terminal", "monitor", "settings"))
    args = parser.parse_args()
    root = tk.Tk()
    desktop = Desktop(root)
    if args.open:
        root.after(150, lambda: desktop.launch(args.open))
    root.mainloop()


if __name__ == "__main__":
    main()
