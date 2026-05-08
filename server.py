import socket
import threading
import uuid
from protocol import Message, MessageType
from game import VirusGame


class GameServer:
    def __init__(self, host='0.0.0.0', port=5555):
        self.host = host
        self.port = port
        self.server_socket = None
        self.clients = {}
        self.game = VirusGame()
        self.lock = threading.Lock()
        self.running = False

    def start(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(6)
        self.running = True

        print(f"服务器启动于 {self.host}:{self.port}")
        print("等待玩家连接...")

        while self.running:
            try:
                client_socket, address = self.server_socket.accept()
                thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_socket, address)
                )
                thread.daemon = True
                thread.start()
            except Exception as e:
                if self.running:
                    print(f"接受连接错误: {e}")

    def handle_client(self, client_socket, address):
        player_id = None
        try:
            while self.running:
                data = client_socket.recv(4096)
                if not data:
                    break

                msg = Message.decode(data)
                if not msg:
                    continue

                msg_type = msg.get('type')
                msg_data = msg.get('data', {})

                with self.lock:
                    if msg_type == MessageType.JOIN:
                        player_id, response = self.handle_join(client_socket, msg_data)
                        if player_id:
                            self.clients[player_id] = client_socket

                    elif msg_type == MessageType.START_GAME:
                        self.handle_start_game(player_id)

                    elif msg_type == MessageType.PLAY_CARD:
                        self.handle_play_card(player_id, msg_data)

                    elif msg_type == MessageType.DISCARD:
                        self.handle_discard(player_id, msg_data)

                    elif msg_type == MessageType.END_TURN:
                        self.handle_end_turn(player_id)

                    elif msg_type == MessageType.GET_TARGETS:
                        self.handle_get_targets(player_id, msg_data)

                    elif msg_type == MessageType.LEAVE:
                        self.handle_leave(player_id)
                        break

                    if player_id and self.game.state.phase != "waiting":
                        self.broadcast_state()

        except Exception as e:
            print(f"处理客户端错误 {address}: {e}")
        finally:
            if player_id:
                with self.lock:
                    if player_id in self.clients:
                        del self.clients[player_id]
                    player = self.game.get_player(player_id)
                    if player:
                        player.connected = False
            try:
                client_socket.close()
            except:
                pass

    def handle_join(self, client_socket, data) -> tuple:
        name = data.get('name', f'玩家{len(self.game.state.players) + 1}')

        if self.game.state.phase != "waiting":
            return None, {'error': '游戏已经开始'}

        if len(self.game.state.players) >= 6:
            return None, {'error': '已达到最大玩家数(6)'}

        player_id = str(uuid.uuid4())[:8]
        self.game.add_player(player_id, name)

        print(f"玩家 {name} 加入游戏 (ID: {player_id})")
        print(f"当前玩家数: {len(self.game.state.players)}/6")

        response = Message.encode(MessageType.JOIN, {
            'player_id': player_id,
            'message': f'欢迎 {name}！等待其他玩家...'
        })
        client_socket.send(response)

        return player_id, None

    def handle_start_game(self, player_id: str):
        if len(self.game.state.players) < 2:
            error_msg = Message.encode(MessageType.ERROR, {'message': '需要至少2名玩家才能开始'})
            self.clients[player_id].send(error_msg)
            return

        self.game.start_game()
        print(f"游戏开始! 当前玩家: {[p.name for p in self.game.state.players.values()]}")
        self.broadcast_state()

    def handle_play_card(self, player_id: str, data):
        card_index = data.get('card_index')
        target = data.get('target')

        if player_id != self.game.state.current_turn:
            error_msg = Message.encode(MessageType.ERROR, {'message': '不是你的回合'})
            self.clients[player_id].send(error_msg)
            return

        success, result = self.game.play_card(player_id, card_index, target)

        if success:
            response = Message.encode(MessageType.ACTION_RESULT, {
                'message': result,
                'game_over': self.game.state.phase == 'game_over',
                'winner': self.game.state.winner
            })
            self.clients[player_id].send(response)
            print(f"玩家 {self.game.get_player(player_id).name}: {result}")
        else:
            error_msg = Message.encode(MessageType.ERROR, {'message': result})
            self.clients[player_id].send(error_msg)

    def handle_discard(self, player_id: str, data):
        card_indices = data.get('card_indices', [])

        if player_id != self.game.state.current_turn:
            error_msg = Message.encode(MessageType.ERROR, {'message': '不是你的回合'})
            self.clients[player_id].send(error_msg)
            return

        success, result = self.game.discard_cards(player_id, card_indices)

        if success:
            response = Message.encode(MessageType.ACTION_RESULT, {'message': result})
            self.clients[player_id].send(response)
            print(f"玩家 {self.game.get_player(player_id).name}: {result}")
        else:
            error_msg = Message.encode(MessageType.ERROR, {'message': result})
            self.clients[player_id].send(error_msg)

    def handle_end_turn(self, player_id: str):
        if player_id != self.game.state.current_turn:
            error_msg = Message.encode(MessageType.ERROR, {'message': '不是你的回合'})
            self.clients[player_id].send(error_msg)
            return

        success, result = self.game.next_turn(player_id)

        if success:
            response = Message.encode(MessageType.ACTION_RESULT, {'message': result})
            self.clients[player_id].send(response)
            print(f"玩家 {self.game.get_player(player_id).name}: {result}")
        else:
            error_msg = Message.encode(MessageType.ERROR, {'message': result})
            self.clients[player_id].send(error_msg)

    def handle_get_targets(self, player_id: str, data):
        card_index = data.get('card_index')
        targets = self.game.get_valid_targets(player_id, card_index)
        response = Message.encode(MessageType.TARGETS, {
            'card_index': card_index,
            'targets': targets
        })
        self.clients[player_id].send(response)

    def handle_leave(self, player_id: str):
        player = self.game.get_player(player_id)
        if player:
            print(f"玩家 {player.name} 离开游戏")
            player.connected = False

    def broadcast_state(self):
        state = self.game.state.to_dict()
        msg = Message.encode(MessageType.GAME_STATE, state)

        disconnected = []
        for player_id, client_socket in self.clients.items():
            try:
                client_socket.send(msg)
            except:
                disconnected.append(player_id)

        for player_id in disconnected:
            if player_id in self.clients:
                del self.clients[player_id]
            player = self.game.get_player(player_id)
            if player:
                player.connected = False

        if self.game.state.phase == 'game_over':
            winner = self.game.get_player(self.game.state.winner)
            if winner:
                print(f"游戏结束! 获胜者: {winner.name}")

    def stop(self):
        self.running = False
        if self.server_socket:
            self.server_socket.close()


if __name__ == '__main__':
    import sys

    port = 5555
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"无效端口: {sys.argv[1]}")

    server = GameServer(port=port)
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n服务器关闭中...")
        server.stop()
