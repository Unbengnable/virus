import tkinter as tk
from tkinter import ttk, messagebox
import threading
import socket
import time
from protocol import Message, MessageType


class MatchingScreen:
    def __init__(self, parent, main_menu):
        self.main_menu = main_menu
        self.parent = parent
        self.player_id = None
        self.room_key = None
        self.is_host = False
        self.running = True
        self.players = []
        self.lobby_socket = None
        self.receive_thread = None

        self.win = tk.Toplevel(parent)
        self.win.title("密钥匹配")
        self.win.resizable(False, False)

        screen_width = self.win.winfo_screenwidth()
        screen_height = self.win.winfo_screenheight()
        window_width = 450
        window_height = 350
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.win.geometry(f"{window_width}x{window_height}+{x}+{y}")

        self.win.configure(bg='#2b2b2b')
        self.win.protocol("WM_DELETE_WINDOW", self.on_cancel)

        main_frame = tk.Frame(self.win, bg='#2b2b2b')
        main_frame.pack(fill='both', expand=True, padx=30, pady=20)

        self.title_label = tk.Label(
            main_frame,
            text="加入房间",
            font=("Microsoft YaHei", 18, "bold"),
            fg='white',
            bg='#2b2b2b'
        )
        self.title_label.pack(pady=(0, 20))

        input_frame = tk.Frame(main_frame, bg='#2b2b2b')
        input_frame.pack()

        tk.Label(input_frame, text="密钥:", font=("Microsoft YaHei", 12),
                 fg='white', bg='#2b2b2b').grid(row=0, column=0, sticky='e', pady=8)
        self.key_entry = tk.Entry(input_frame, font=("Microsoft YaHei", 12),
                                  width=15, bg='#3b3b3b', fg='white',
                                  insertbackground='white', relief='flat')
        self.key_entry.grid(row=0, column=1, pady=8, padx=10)

        tk.Label(input_frame, text="昵称:", font=("Microsoft YaHei", 12),
                 fg='white', bg='#2b2b2b').grid(row=1, column=0, sticky='e', pady=8)
        self.name_entry = tk.Entry(input_frame, font=("Microsoft YaHei", 12),
                                    width=15, bg='#3b3b3b', fg='white',
                                    insertbackground='white', relief='flat')
        self.name_entry.grid(row=1, column=1, pady=8, padx=10)

        btn_frame = tk.Frame(main_frame, bg='#2b2b2b')
        btn_frame.pack(pady=20)

        self.join_btn = tk.Button(btn_frame, text="加入",
                                   font=("Microsoft YaHei", 12, "bold"),
                                   width=8, height=1,
                                   bg='#4ecdc4', fg='white',
                                   relief='flat', cursor='hand2',
                                   command=self.on_join)
        self.join_btn.pack(side='left', padx=5)

        self.create_btn = tk.Button(btn_frame, text="创建房间",
                                     font=("Microsoft YaHei", 12, "bold"),
                                     width=8, height=1,
                                     bg='#ff6b6b', fg='white',
                                     relief='flat', cursor='hand2',
                                     command=self.on_create)
        self.create_btn.pack(side='left', padx=5)

        self.cancel_btn = tk.Button(main_frame, text="取消",
                                     font=("Microsoft YaHei", 10),
                                     width=10, height=1,
                                     bg='#555555', fg='white',
                                     relief='flat', cursor='hand2',
                                     command=self.on_cancel)
        self.cancel_btn.pack(pady=10)

        self.status_label = tk.Label(main_frame, text="",
                                      font=("Microsoft YaHei", 10),
                                      fg='#888888', bg='#2b2b2b')
        self.status_label.pack(pady=10)

        self.waiting_frame = tk.Frame(main_frame, bg='#2b2b2b')

    def on_join(self):
        key = self.key_entry.get().strip().upper()
        name = self.name_entry.get().strip()

        if not key:
            messagebox.showerror("错误", "请输入密钥")
            return
        if not name:
            messagebox.showerror("错误", "请输入昵称")
            return

        self.connect_to_lobby(key, name, is_host=False)

    def on_create(self):
        name = self.name_entry.get().strip()

        if not name:
            messagebox.showerror("错误", "请输入昵称")
            return

        self.connect_to_lobby(None, name, is_host=True)

    def connect_to_lobby(self, room_key, name, is_host):
        host = self.key_entry.get().strip() if not is_host else 'localhost'
        if not host:
            host = 'localhost'

        try:
            self.lobby_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.lobby_socket.connect((host, 5556))

            if is_host:
                msg = Message.encode(MessageType.CREATE_ROOM, {'name': name})
            else:
                msg = Message.encode(MessageType.JOIN_ROOM, {'name': name, 'room_key': room_key})

            self.lobby_socket.send(msg)

            data = self.lobby_socket.recv(4096)
            response = Message.decode(data)

            if not response:
                messagebox.showerror("错误", "连接失败")
                return

            if response.get('type') == MessageType.ERROR:
                messagebox.showerror("错误", response.get('data', {}).get('message', '未知错误'))
                return

            msg_type = response.get('type')
            data = response.get('data', {})

            if msg_type == MessageType.CREATE_ROOM:
                self.player_id = data.get('player_id')
                self.room_key = data.get('room_key')
                self.is_host = True
                self.show_waiting_room()

            elif msg_type == MessageType.JOIN_ROOM:
                self.player_id = data.get('player_id')
                self.room_key = data.get('room_key')
                self.is_host = False
                self.show_waiting_room()

        except Exception as e:
            messagebox.showerror("错误", f"连接失败: {e}")

    def show_waiting_room(self):
        for widget in self.win.winfo_children():
            widget.pack_forget()

        main_frame = tk.Frame(self.win, bg='#2b2b2b')
        main_frame.pack(fill='both', expand=True, padx=30, pady=20)

        self.title_label = tk.Label(
            main_frame,
            text=f"房间密钥: {self.room_key}",
            font=("Microsoft YaHei", 20, "bold"),
            fg='#ff6b6b',
            bg='#2b2b2b'
        )
        self.title_label.pack(pady=(0, 10))

        self.status_label = tk.Label(
            main_frame,
            text="等待玩家加入...",
            font=("Microsoft YaHei", 12),
            fg='#888888',
            bg='#2b2b2b'
        )
        self.status_label.pack(pady=(0, 10))

        list_frame = tk.Frame(main_frame, bg='#3b3b3b')
        list_frame.pack(fill='both', expand=True, pady=10)

        self.player_listbox = tk.Listbox(list_frame, font=("Microsoft YaHei", 11),
                                          bg='#3b3b3b', fg='white',
                                          relief='flat', selectmode='single')
        self.player_listbox.pack(fill='both', expand=True, padx=5, pady=5)

        btn_frame = tk.Frame(main_frame, bg='#2b2b2b')
        btn_frame.pack(pady=10)

        if self.is_host:
            self.start_btn = tk.Button(btn_frame, text="开始游戏",
                                       font=("Microsoft YaHei", 12, "bold"),
                                       width=10, height=1,
                                       bg='#4ecdc4', fg='white',
                                       relief='flat', cursor='hand2',
                                       command=self.on_start_game)
            self.start_btn.pack(side='left', padx=5)

        self.cancel_btn = tk.Button(btn_frame, text="离开房间",
                                     font=("Microsoft YaHei", 10),
                                     width=10, height=1,
                                     bg='#555555', fg='white',
                                     relief='flat', cursor='hand2',
                                     command=self.on_cancel)
        self.cancel_btn.pack(side='left', padx=5)

        self.receive_thread = threading.Thread(target=self.receive_loop)
        self.receive_thread.daemon = True
        self.receive_thread.start()

    def receive_loop(self):
        while self.running:
            try:
                data = self.lobby_socket.recv(8192)
                if not data:
                    break

                msg = Message.decode(data)
                if not msg:
                    continue

                self.handle_message(msg)

            except Exception as e:
                if self.running:
                    print(f"接收消息错误: {e}")
                break

    def handle_message(self, msg):
        msg_type = msg.get('type')
        data = msg.get('data', {})

        if msg_type == MessageType.ROOM_INFO:
            self.players = data.get('players', [])
            self.update_player_list()

        elif msg_type == MessageType.MATCH_START:
            self.on_match_start(data)

        elif msg_type == MessageType.ERROR:
            messagebox.showerror("错误", data.get('message', '未知错误'))

    def update_player_list(self):
        self.player_listbox.delete(0, tk.END)
        for p in self.players:
            name = p.get('name', '未知')
            if p.get('is_host'):
                name += ' (房主)'
            self.player_listbox.insert(tk.END, name)

        count = len(self.players)
        self.status_label.config(text=f"玩家 {count}/6")

        if self.is_host and count >= 2:
            self.start_btn.config(state='normal')
        else:
            if self.is_host:
                self.start_btn.config(state='disabled')

    def on_start_game(self):
        try:
            msg = Message.encode(MessageType.START_GAME)
            self.lobby_socket.send(msg)
        except:
            pass

    def on_match_start(self, data):
        self.running = False
        if self.lobby_socket:
            try:
                self.lobby_socket.close()
            except:
                pass

        game_port = data.get('game_port')
        host_id = data.get('host_id')
        players = data.get('players', [])

        self.win.withdraw()

        from gui.game_board import GameBoard
        GameBoard(self.parent, self.main_menu, self.player_id, f'localhost:{game_port}', players, host_id)

    def on_cancel(self):
        self.running = False
        if self.lobby_socket:
            try:
                msg = Message.encode(MessageType.LEAVE_ROOM)
                self.lobby_socket.send(msg)
                self.lobby_socket.close()
            except:
                pass
        self.win.destroy()
        self.main_menu.show()
