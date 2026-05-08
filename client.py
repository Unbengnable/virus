import socket
import threading
import sys
import os
import time
from protocol import Message, MessageType
from models import CardType, Color, MedicalActionType


class GameClient:
    COLOR_MAP = {
        'red': '\033[91m',
        'blue': '\033[94m',
        'green': '\033[92m',
        'yellow': '\033[93m',
        'rainbow': '\033[95m',
    }
    RESET = '\033[0m'
    BOLD = '\033[1m'

    def __init__(self, host='localhost', port=5555):
        self.host = host
        self.port = port
        self.socket = None
        self.player_id = None
        self.player_name = None
        self.game_state = None
        self.running = True
        self.waiting_for_input = False
        self.input_lock = threading.Lock()
        self.input_cond = threading.Condition(self.input_lock)
        self.pending_input = None
        self.targets = []

    def connect(self, name: str) -> bool:
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.player_name = name

            msg = Message.encode(MessageType.JOIN, {'name': name})
            self.socket.send(msg)

            response_data = self.socket.recv(4096)
            response = Message.decode(response_data)

            if response.get('type') == MessageType.JOIN:
                data = response.get('data', {})
                self.player_id = data.get('player_id')
                print(f"\n{data.get('message', '连接成功')}")
                print(f"你的玩家ID: {self.player_id}")
                return True
            elif response.get('type') == MessageType.ERROR:
                print(f"\n错误: {response.get('data', {}).get('message', '未知错误')}")
                return False

        except Exception as e:
            print(f"\n连接失败: {e}")
            return False

        return True

    def start_receiving(self):
        thread = threading.Thread(target=self.receive_loop)
        thread.daemon = True
        thread.start()

    def receive_loop(self):
        while self.running:
            try:
                data = self.socket.recv(8192)
                if not data:
                    break

                msg = Message.decode(data)
                if not msg:
                    continue

                self.handle_message(msg)

            except Exception as e:
                if self.running:
                    print(f"\n接收消息错误: {e}")
                break

    def handle_message(self, msg):
        msg_type = msg.get('type')
        data = msg.get('data', {})

        if msg_type == MessageType.GAME_STATE:
            self.game_state = data
            self.redraw()

        elif msg_type == MessageType.ERROR:
            print(f"\n{self.COLOR_MAP['red']}错误: {data.get('message', '未知错误')}{self.RESET}")
            self.wait_for_input()

        elif msg_type == MessageType.ACTION_RESULT:
            print(f"\n{self.COLOR_MAP['green']}{data.get('message', '操作成功')}{self.RESET}")
            time.sleep(0.5)
            self.redraw()

        elif msg_type == MessageType.TARGETS:
            self.targets = data.get('targets', [])
            card_index = data.get('card_index')

        elif msg_type == MessageType.GAME_OVER:
            winner_id = data.get('winner')
            self.game_state = data.get('state', {})
            self.redraw()
            if winner_id:
                players = self.game_state.get('players', {})
                winner = players.get(winner_id, {}).get('name', '未知')
                print(f"\n{self.BOLD}{self.COLOR_MAP['rainbow']}游戏结束! 获胜者: {winner}{self.RESET}")

    def redraw(self):
        if not self.game_state:
            return

        os.system('cls' if os.name == 'nt' else 'clear')

        state = self.game_state
        players = state.get('players', {})
        deck_count = state.get('deck_count', 0)
        turn_number = state.get('turn_number', 0)
        current_turn = state.get('current_turn')
        phase = state.get('phase', 'waiting')

        print(f"\n{self.BOLD}=== 病毒在跳舞 ==={self.RESET}")
        print(f"回合: {turn_number} | 牌堆剩余: {deck_count}")
        print()

        current_player = players.get(current_turn, {})
        current_name = current_player.get('name', '未知')
        is_my_turn = current_turn == self.player_id

        if phase == 'waiting':
            print(f"{self.BOLD}等待游戏开始...{self.RESET}")
            print(f"当前玩家: {len(players)}/6")
            for pid, p in players.items():
                marker = " ← 你" if pid == self.player_id else ""
                print(f"  - {p.get('name', '未知')}{marker}")
            print(f"\n等待房主输入 'start' 开始游戏")
            return

        if phase == 'game_over':
            winner = state.get('winner')
            if winner:
                winner_name = players.get(winner, {}).get('name', '未知')
                print(f"\n{self.BOLD}{self.COLOR_MAP['rainbow']}游戏结束! 获胜者: {winner_name}{self.RESET}")

        print(f"{self.BOLD}当前回合: {current_name}{self.RESET}")
        if is_my_turn:
            print(f"{self.COLOR_MAP['green']}[这是你的回合!]{self.RESET}")

        print()

        for pid, p in players.items():
            organs = p.get('organs', [])
            hand_count = len(p.get('hand', []))
            marker = ""
            if pid == self.player_id:
                marker = " [你]"
            elif pid == current_turn:
                marker = " [当前]"

            status = ""
            if p.get('connected') is False:
                status = " [离线]"

            print(f"{self.BOLD}{p.get('name', '未知')}{marker}{status}{self.RESET}")
            print(f"  器官: {len(organs)}/4 | 手牌: {hand_count}")

            if organs:
                for i, organ in enumerate(organs):
                    card = organ.get('card', {})
                    color = card.get('color', 'unknown')
                    color_str = self.get_color_str(color)
                    organ_type = card.get('organ_type', 'unknown')

                    status_parts = []
                    if organ.get('is_immune'):
                        status_parts.append('免疫')
                    elif organ.get('viruses', 0) > 0:
                        status_parts.append(f'病毒×{organ.get("viruses")}')
                    if organ.get('vaccines', 0) > 0:
                        status_parts.append(f'疫苗×{organ.get("vaccines")}')

                    status_str = f" ({', '.join(status_parts)})" if status_parts else ""
                    print(f"    [{i}] {color_str}{organ_type}{status_str}{self.RESET}")

            if marker == " [你]" or self.player_id not in players:
                pass

            print()

        my_player = players.get(self.player_id, {})
        my_hand = my_player.get('hand', [])

        print(f"{self.BOLD}你的手牌:{self.RESET}")
        if my_hand:
            for i, card in enumerate(my_hand):
                color = card.get('color', 'unknown')
                card_type = card.get('card_type', 'unknown')
                color_str = self.get_color_str(color)

                if card_type == 'organ':
                    desc = f"{color_str}{card.get('organ_type', '')}{self.RESET}"
                elif card_type == 'virus':
                    desc = f"{color_str}病毒{self.RESET}"
                elif card_type == 'medicine':
                    desc = f"{color_str}药物{self.RESET}"
                elif card_type == 'medical_action':
                    action = card.get('medical_action', '')
                    desc = f"{color_str}{action}{self.RESET}"
                else:
                    desc = f"{color_str}{card_type}{self.RESET}"

                print(f"  [{i}] {desc}")
        else:
            print("  (无手牌)")

        print()

    def get_color_str(self, color: str) -> str:
        if color in self.COLOR_MAP:
            return f"{self.COLOR_MAP[color]}"
        return ""

    def get_organ_color_str(self, organ_data: dict) -> str:
        card = organ_data.get('card', {})
        color = card.get('color', 'unknown')
        return self.get_color_str(color)

    def wait_for_input(self):
        if self.waiting_for_input:
            with self.input_lock:
                self.input_cond.wait()
        else:
            input("按回车继续...")

    def set_input(self, value):
        with self.input_lock:
            self.pending_input = value
            self.waiting_for_input = False
            self.input_cond.notify()

    def send_message(self, msg_type: str, data: dict = None):
        msg = Message.encode(msg_type, data)
        try:
            self.socket.send(msg)
        except Exception as e:
            print(f"发送消息失败: {e}")

    def request_targets(self, card_index: int):
        self.send_message(MessageType.GET_TARGETS, {'card_index': card_index})
        time.sleep(0.2)
        return self.targets

    def send_play_card(self, card_index: int, target: dict = None):
        self.send_message(MessageType.PLAY_CARD, {
            'card_index': card_index,
            'target': target
        })

    def send_discard(self, card_indices: list):
        self.send_message(MessageType.DISCARD, {'card_indices': card_indices})

    def send_end_turn(self):
        self.send_message(MessageType.END_TURN)

    def send_start_game(self):
        self.send_message(MessageType.START_GAME)

    def send_leave(self):
        self.send_message(MessageType.LEAVE)
        self.running = False

    def is_my_turn(self) -> bool:
        if not self.game_state:
            return False
        return self.game_state.get('current_turn') == self.player_id

    def run(self):
        self.start_receiving()

        print(f"\n{'='*50}")
        print("  病毒在跳舞 - 多人在线版")
        print(f"{'='*50}")
        print()

        host = input("服务器地址 (直接回车默认 localhost): ").strip() or 'localhost'
        port_str = input("端口 (直接回车默认 5555): ").strip() or '5555'

        try:
            port = int(port_str)
        except ValueError:
            print("无效端口，使用默认 5555")
            port = 5555

        name = input("你的名字: ").strip() or f"玩家{random.randint(1000, 9999)}"

        import random
        if not name:
            name = f"玩家{random.randint(1000, 9999)}"

        if not self.connect(name):
            print("连接失败，按回车退出...")
            input()
            return

        self.send_message(MessageType.JOIN, {'name': name})

        print("\n输入 'help' 查看帮助")

        while self.running:
            if self.game_state and self.game_state.get('phase') == 'waiting':
                cmd = input("\n> ").strip().lower()
                if cmd == 'start':
                    self.send_start_game()
                elif cmd == 'players':
                    if self.game_state:
                        players = self.game_state.get('players', {})
                        print(f"当前玩家: {len(players)}/6")
                        for pid, p in players.items():
                            marker = " (你)" if pid == self.player_id else ""
                            print(f"  - {p.get('name', '未知')}{marker}")
                elif cmd == 'help':
                    print("\n命令:")
                    print("  start   - 开始游戏 (需要至少2人)")
                    print("  players - 查看当前玩家")
                    print("  quit    - 退出游戏")
                elif cmd == 'quit':
                    self.send_leave()
                    break
                continue

            if not self.is_my_turn():
                time.sleep(0.5)
                continue

            self.redraw()
            print("\n操作:")
            print("  [0-9]  出牌")
            print("  d      弃牌")
            print("  e      结束回合")
            print("  help   帮助")
            print("  quit   退出")

            cmd = input("\n> ").strip().lower()

            if cmd == 'help':
                print("\n出牌: 输入牌号(如 0,1,2)，然后按提示选择目标")
                print("弃牌: 输入 d，再选择要弃的牌")
                print("结束回合: 输入 e 自动补牌并结束")
                continue
            elif cmd == 'quit':
                self.send_leave()
                break
            elif cmd == 'e':
                self.send_end_turn()
            elif cmd == 'd':
                self.handle_discard_phase()
            elif cmd.isdigit():
                card_index = int(cmd)
                self.handle_play_phase(card_index)

    def handle_play_phase(self, card_index: int):
        if not self.game_state:
            return

        my_player = self.game_state.get('players', {}).get(self.player_id, {})
        hand = my_player.get('hand', [])

        if card_index < 0 or card_index >= len(hand):
            print(f"无效的牌号: {card_index}")
            return

        card = hand[card_index]

        targets = self.request_targets(card_index)

        if card.get('card_type') == 'organ':
            self.send_play_card(card_index)
            return

        if not targets:
            print("没有可用目标")
            return

        print("\n选择目标:")
        for i, t in enumerate(targets):
            print(f"  {i}: {t.get('description', '未知')}")
        print("  c: 取消")

        choice = input("> ").strip().lower()

        if choice == 'c':
            return

        if choice.isdigit():
            target_idx = int(choice)
            if 0 <= target_idx < len(targets):
                target = targets[target_idx]
                self.send_play_card(card_index, target)
            else:
                print("无效选择")
        else:
            print("无效输入")

    def handle_discard_phase(self):
        if not self.game_state:
            return

        my_player = self.game_state.get('players', {}).get(self.player_id, {})
        hand = my_player.get('hand', [])

        if not hand:
            print("没有手牌可弃")
            return

        print("\n选择要弃的牌 (输入编号，如 0,1,2，用逗号分隔):")
        for i, card in enumerate(hand):
            color = card.get('color', 'unknown')
            card_type = card.get('card_type', 'unknown')
            color_str = self.get_color_str(color)

            if card_type == 'organ':
                desc = f"{color_str}{card.get('organ_type', '')}{self.RESET}"
            elif card_type == 'virus':
                desc = f"{color_str}病毒{self.RESET}"
            elif card_type == 'medicine':
                desc = f"{color_str}药物{self.RESET}"
            elif card_type == 'medical_action':
                desc = f"{color_str}{card.get('medical_action', '')}{self.RESET}"
            else:
                desc = f"{color_str}{card_type}{self.RESET}"

            print(f"  {i}: {desc}")

        print("  c: 取消")

        choice = input("> ").strip().lower()

        if choice == 'c':
            return

        try:
            indices = [int(x.strip()) for x in choice.split(',')]
            self.send_discard(indices)
        except ValueError:
            print("无效输入")

    def close(self):
        self.running = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass


if __name__ == '__main__':
    client = GameClient()
    try:
        client.run()
    except KeyboardInterrupt:
        print("\n退出中...")
    finally:
        client.close()
