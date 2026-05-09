import tkinter as tk
from tkinter import font as tkfont


class MainMenu:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("病毒在跳舞")
        self.root.resizable(False, False)

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        window_width = 500
        window_height = 400
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")

        self.root.configure(bg='#2b2b2b')

        title_font = tkfont.Font(family="Microsoft YaHei", size=32, weight="bold")
        btn_font = tkfont.Font(family="Microsoft YaHei", size=16, weight="bold")

        title_frame = tk.Frame(self.root, bg='#2b2b2b')
        title_frame.pack(expand=True)

        title_label = tk.Label(
            title_frame,
            text="病毒在跳舞",
            font=title_font,
            fg='#ff6b6b',
            bg='#2b2b2b'
        )
        title_label.pack(pady=(0, 60))

        subtitle_label = tk.Label(
            title_frame,
            text="Virus! 多人在线版",
            font=tkfont.Font(family="Microsoft YaHei", size=14),
            fg='#888888',
            bg='#2b2b2b'
        )
        subtitle_label.pack(pady=(0, 40))

        btn_frame = tk.Frame(self.root, bg='#2b2b2b')
        btn_frame.pack(expand=True)

        self.start_btn = tk.Button(
            btn_frame,
            text="开始游戏",
            font=btn_font,
            width=15,
            height=2,
            bg='#4ecdc4',
            fg='white',
            relief='flat',
            cursor='hand2',
            command=self.on_start
        )
        self.start_btn.pack(pady=15)

        self.exit_btn = tk.Button(
            btn_frame,
            text="退出游戏",
            font=btn_font,
            width=15,
            height=2,
            bg='#ff6b6b',
            fg='white',
            relief='flat',
            cursor='hand2',
            command=self.on_exit
        )
        self.exit_btn.pack(pady=15)

        self.start_btn.bind("<Enter>", lambda e: self.start_btn.config(bg='#45b7aa'))
        self.start_btn.bind("<Leave>", lambda e: self.start_btn.config(bg='#4ecdc4'))
        self.exit_btn.bind("<Enter>", lambda e: self.exit_btn.config(bg='#ee5a5a'))
        self.exit_btn.bind("<Leave>", lambda e: self.exit_btn.config(bg='#ff6b6b'))

    def on_start(self):
        self.root.withdraw()
        from gui.matching_screen import MatchingScreen
        MatchingScreen(self.root, self)

    def on_exit(self):
        self.root.quit()

    def show(self):
        self.root.deiconify()

    def run(self):
        self.root.mainloop()


if __name__ == '__main__':
    app = MainMenu()
    app.run()
