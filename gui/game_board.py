import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import socket
import time
import random
import json
from protocol import Message, MessageType


COLOR_MAP = {
    'red': '#ff6b6b',
    'blue': '#4ecdc4',
    'green': '#95d5b2',
    'yellow': '#ffe66d',
    'rainbow': '#dda0dd',
}


class GameBoard:
    def __init__(self, parent, main_menu, player_id, game_address, players, host_id):
        self.parent = parent
        self.main_menu = main_menu
        self.player_id = player_id
        self.game_address = game_address
        self.players = players
        self.host_id = host_id
        self.game_socket = None
        self.running = True
        self.game_state = None
        self.targets = []
        self.selected_card_index = None
        self.is_my_turn = False

        self.win = tk.Toplevel(parent)
        self.win.title("病毒在跳舞 - 游戏")
        self.win.resizable(True, True)

        screen_width = self.win.winfo_screenwidth()
        screen_height = self.win.winfo_screenheight()
        window_width = 1000
        window_height = 700
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.win.geometry(f"{window_width}x{window_height}+{x}+{y}")

        self.win.configure(bg='#1a1a2e')
        self.win.protocol("WM_DELETE_WINDOW", self.on_close)

        self.top_frame = tk.Frame(self.win, bg='#1a1a2e')
        self.top_frame.pack(side='top', fill='x', padx=10, pady=5)

        self.info_label = tk.Label(
            self.top_frame, text="",
            font=("Microsoft YaHei", 12),
            fg='white', bg='#1a1a2e'
        )
        self.info_label.pack(side='left')

        self.status_label = tk.Label(
            self.top_frame, text="",
            font=("Microsoft YaHei", 14, "bold"),
            fg='#ff6b6b', bg='#1a1a2e'
        )
        self.status_label.pack(side='right')

        self.main_frame = tk.Frame(self.win, bg='#1a1a2e')
        self.main_frame.pack(fill='both', expand=True, padx=10, pady=5)

        self.players_frame = tk.Frame(self.main_frame, bg='#1a1a2e')
        self.players_frame.pack(side='left', fill='y', padx=(0, 10))

        self.game_frame = tk.Frame(self.main_frame, bg='#16213e')
        self.game_frame.pack(side='left', fill='both', expand=True)

        self.bottom_frame = tk.Frame(self.win, bg='#1a1a2e')
        self.bottom_frame.pack(side='bottom', fill='x', padx=10, pady=5)

        self.hand_frame = tk.Frame(self.bottom_frame, bg='#1a1a2e')
        self.hand_frame.pack(fill='x', pady=5)

        self.action_frame = tk.Frame(self.bottom_frame, bg='#1a1a2e')
        self.action_frame.pack(fill='x')

        self.connect_to_game()

    def connect_to_game(self):
        try:
            host, port = self.game_address.split(':')
            self.game_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.game_socket.connect((host, int(port)))

            msg = Message.encode(MessageType.JOIN, {'name': self.get_player_name()})
            self.game_socket.send(msg)

            data = self.game_socket.recv(8192)
            response = Message.decode(data)

            if response and response.get('type') == MessageType.JOIN:
                self.player_id = response.get('data', {}).get('player_id', self.player_id)

            self.receive_thread = threading.Thread(target=self.receive_loop)
            self.receive_thread.daemon = True
            self.receive_thread.start()

            self.update_ui()

        except Exception as e:
            messagebox.showerror("错误", f"连接游戏服务器失败: {e}")
            self.on_close()

    def get_player_name(self):
        for p in self.players:
            if p.get('id') == self.player_id:
                return p.get('name', '玩家')
        return '玩家'

    def receive_loop(self):
        while self.running:
            try:
                data = self.game_socket.recv(8192)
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

        if msg_type == MessageType.GAME_STATE:
            self.game_state = data
            self.update_ui()

        elif msg_type == MessageType.ACTION_RESULT:
            action_msg = data.get('message', '操作成功')
            self.show_action_message(action_msg)
            time.sleep(0.5)
            self.update_ui()

        elif msg_type == MessageType.ERROR:
            messagebox.showerror("错误", data.get('message', '未知错误'))

        elif msg_type == MessageType.GAME_OVER:
            self.on_game_over(data)

    def update_ui(self):
        if not self.game_state:
            return

        state = self.game_state
        players = state.get('players', {})
        turn_number = state.get('turn_number', 0)
        deck_count = state.get('deck_count', 0)
        current_turn = state.get('current_turn')
        phase = state.get('phase', 'waiting')

        self.info_label.config(text=f"回合: {turn_number} | 牌堆: {deck_count}")
        self.status_label.config(text="")

        for widget in self.players_frame.winfo_children():
            widget.destroy()

        my_player = players.get(self.player_id, {})
        my_hand = my_player.get('hand', [])
        my_organs = my_player.get('organs', [])

        for pid, p in players.items():
            player_frame = tk.Frame(self.players_frame, bg='#2b2b2e', padx=5, pady=5)
            player_frame.pack(fill='x', pady=2)

            is_current = pid == current_turn
            marker = " ◀" if is_current else ""
            marker += " [你]" if pid == self.player_id else ""

            color = '#4ecdc4' if is_current else '#888888'

            tk.Label(player_frame, text=f"{p.get('name', '未知')}{marker}",
                     font=("Microsoft YaHei", 10, "bold"),
                     fg=color, bg='#2b2b2e', anchor='w').pack(fill='x')

            organs_count = len(p.get('organs', []))
            hand_count = len(p.get('hand', []))
            tk.Label(player_frame, text=f"器官: {organs_count}/4 | 手牌: {hand_count}",
                     font=("Microsoft YaHei", 9),
                     fg='#aaaaaa', bg='#2b2b2e', anchor='w').pack(fill='x')

            if pid == self.player_id:
                for i, organ in enumerate(my_organs):
                    self.draw_organ_in_player_list(player_frame, organ, i)

        for widget in self.game_frame.winfo_children():
            widget.destroy()

        if phase == 'waiting':
            tk.Label(self.game_frame, text="等待游戏开始...",
                     font=("Microsoft YaHei", 16), fg='white', bg='#16213e').pack()
            return

        if self.is_my_turn:
            self.status_label.config(text="[你的回合]", fg='#4ecdc4')

        for widget in self.hand_frame.winfo_children():
            widget.destroy()

        tk.Label(self.hand_frame, text="你的手牌:",
                 font=("Microsoft YaHei", 11, "bold"),
                 fg='white', bg='#1a1a2e').pack(side='left', padx=(0, 10))

        for i, card in enumerate(my_hand):
            self.draw_card(i, card)

        self.draw_action_buttons()

    def draw_organ_in_player_list(self, parent, organ, index):
        card = organ.get('card', {})
        color = card.get('color', 'unknown')
        organ_type = card.get('organ_type', '器官')

        bg_color = COLOR_MAP.get(color, '#888888')

        status_parts = []
        if organ.get('is_immune'):
            status_parts.append('免疫')
        elif organ.get('viruses', 0) > 0:
            status_parts.append(f'病毒×{organ.get("viruses")}')
        if organ.get('vaccines', 0) > 0:
            status_parts.append(f'疫苗×{organ.get("vaccines")}')

        status = ', '.join(status_parts) if status_parts else '健康'
        status_color = '#ff6b6b' if '病毒' in status else '#95d5b2'

        frame = tk.Frame(parent, bg='#3b3b3e', padx=3, pady=2)
        frame.pack(fill='x', pady=1)

        tk.Label(frame, text=f"  {organ_type}",
                 font=("Microsoft YaHei", 8),
                 fg=bg_color, bg='#3b3b3e', anchor='w').pack(side='left')

        tk.Label(frame, text=f"({status})",
                 font=("Microsoft YaHei", 8),
                 fg=status_color, bg='#3b3b3e', anchor='e').pack(side='right')

    def draw_card(self, index, card):
        card_type = card.get('card_type', 'unknown')
        color = card.get('color', 'unknown')
        color_hex = COLOR_MAP.get(color, '#888888')

        if card_type == 'organ':
            desc = card.get('organ_type', '')
        elif card_type == 'virus':
            desc = '病毒'
        elif card_type == 'medicine':
            desc = '药物'
        elif card_type == 'medical_action':
            desc = card.get('medical_action', '')
        else:
            desc = card_type

        btn = tk.Button(
            self.hand_frame,
            text=f"[{index}]\n{desc}",
            font=("Microsoft YaHei", 9),
            width=8, height=2,
            bg=color_hex,
            fg='white',
            relief='raised',
            cursor='hand2',
            command=lambda i=index: self.on_card_click(i)
        )
        btn.pack(side='left', padx=2)

    def draw_action_buttons(self):
        for widget in self.action_frame.winfo_children():
            widget.destroy()

        if self.is_my_turn:
            end_btn = tk.Button(
                self.action_frame, text="结束回合",
                font=("Microsoft YaHei", 10, "bold"),
                width=10, height=1,
                bg='#4ecdc4', fg='white',
                relief='flat', cursor='hand2',
                command=self.on_end_turn
            )
            end_btn.pack(side='left', padx=5)

            if self.selected_card_index is not None:
                cancel_btn = tk.Button(
                    self.action_frame, text="取消选牌",
                    font=("Microsoft YaHei", 10),
                    width=8, height=1,
                    bg='#555555', fg='white',
                    relief='flat', cursor='hand2',
                    command=self.on_cancel_select
                )
                cancel_btn.pack(side='left', padx=5)

    def on_card_click(self, index):
        if not self.is_my_turn:
            return

        if self.game_state:
            players = self.game_state.get('players', {})
            my_player = players.get(self.player_id, {})
            hand = my_player.get('hand', [])

            if index < len(hand):
                card = hand[index]
                card_type = card.get('card_type')

                if card_type == 'organ':
                    self.play_card(index, None)
                else:
                    self.selected_card_index = index
                    self.request_targets(index)

    def request_targets(self, card_index):
        try:
            msg = Message.encode(MessageType.GET_TARGETS, {'card_index': card_index})
            self.game_socket.send(msg)
            time.sleep(0.3)
        except:
            pass

    def play_card(self, card_index, target):
        try:
            msg = Message.encode(MessageType.PLAY_CARD, {
                'card_index': card_index,
                'target': target
            })
            self.game_socket.send(msg)
            self.selected_card_index = None
        except:
            pass

    def on_end_turn(self):
        try:
            msg = Message.encode(MessageType.END_TURN)
            self.game_socket.send(msg)
        except:
            pass

    def on_cancel_select(self):
        self.selected_card_index = None
        self.targets = []
        self.update_ui()

    def show_action_message(self, msg):
        self.status_label.config(text=msg, fg='#95d5b2')

    def on_game_over(self, data):
        winner_id = data.get('winner')
        players = self.game_state.get('players', {})

        if winner_id:
            winner_name = players.get(winner_id, {}).get('name', '未知')
            messagebox.showinfo("游戏结束", f"获胜者: {winner_name}")

        self.on_close()

    def on_close(self):
        self.running = False
        if self.game_socket:
            try:
                msg = Message.encode(MessageType.LEAVE)
                self.game_socket.send(msg)
                self.game_socket.close()
            except:
                pass
        self.win.destroy()
        self.main_menu.show()
