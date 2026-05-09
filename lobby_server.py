import socket
import threading
import uuid
import random
import string
from protocol import Message, MessageType


class LobbyServer:
    def __init__(self, host='0.0.0.0', port=5556):
        self.host = host
        self.port = port
        self.server_socket = None
        self.clients = {}  # player_id -> (socket, is_host)
        self.rooms = {}  # room_key -> {players: [], host_id: str}
        self.player_rooms = {}  # player_id -> room_key
        self.lock = threading.Lock()
        self.running = False

    def start(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(32)
        self.running = True

        print(f"大厅服务器启动于 {self.host}:{self.port}")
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
                data = client_socket.recv(8192)
                if not data:
                    break

                msg = Message.decode(data)
                if not msg:
                    continue

                msg_type = msg.get('type')
                msg_data = msg.get('data', {})

                with self.lock:
                    if msg_type == MessageType.CREATE_ROOM:
                        player_id, response = self.handle_create_room(client_socket, msg_data)

                    elif msg_type == MessageType.JOIN_ROOM:
                        player_id, response = self.handle_join_room(client_socket, msg_data)

                    elif msg_type == MessageType.LEAVE_ROOM:
                        self.handle_leave_room(player_id)

                    elif msg_type == MessageType.START_GAME:
                        self.handle_start_game(player_id)
                        response = None

                    elif msg_type == MessageType.LIST_ROOMS:
                        self.handle_list_rooms(client_socket)

                    if response:
                        client_socket.send(response)

        except Exception as e:
            print(f"处理客户端错误 {address}: {e}")
        finally:
            if player_id and player_id in self.clients:
                del self.clients[player_id]
            try:
                client_socket.close()
            except:
                pass

    def generate_room_key(self) -> str:
        while True:
            key = ''.join(random.choices(string.ascii_uppercase, k=4))
            if key not in self.rooms:
                return key

    def handle_create_room(self, client_socket, data) -> tuple:
        name = data.get('name', f'玩家{len(self.clients) + 1}')
        player_id = str(uuid.uuid4())[:8]

        room_key = self.generate_room_key()

        with self.clients[player_id]:
            pass
        self.clients[player_id] = (client_socket, True)
        self.rooms[room_key] = {
            'host_id': player_id,
            'players': [{'id': player_id, 'name': name, 'is_host': True}],
            'game_port': None
        }
        self.player_rooms[player_id] = room_key

        print(f"玩家 {name} 创建房间，密钥: {room_key}")

        response = Message.encode(MessageType.CREATE_ROOM, {
            'player_id': player_id,
            'room_key': room_key,
            'message': f'房间创建成功！你的密钥是 {room_key}'
        })

        return player_id, response

    def handle_join_room(self, client_socket, data) -> tuple:
        name = data.get('name', f'玩家{len(self.clients) + 1}')
        room_key = data.get('room_key', '').upper()

        if room_key not in self.rooms:
            response = Message.encode(MessageType.ERROR, {'message': '房间不存在或密钥错误'})
            return None, response

        room = self.rooms[room_key]
        if len(room['players']) >= 6:
            response = Message.encode(MessageType.ERROR, {'message': '房间已满'})
            return None, response

        player_id = str(uuid.uuid4())[:8]
        self.clients[player_id] = (client_socket, False)
        self.player_rooms[player_id] = room_key

        room['players'].append({'id': player_id, 'name': name, 'is_host': False})

        print(f"玩家 {name} 加入房间 {room_key}")

        self.broadcast_room_info(room_key)

        response = Message.encode(MessageType.JOIN_ROOM, {
            'player_id': player_id,
            'room_key': room_key,
            'message': '加入成功！'
        })

        return player_id, response

    def handle_leave_room(self, player_id: str):
        if player_id not in self.player_rooms:
            return

        room_key = self.player_rooms[player_id]
        room = self.rooms.get(room_key)

        if not room:
            return

        room['players'] = [p for p in room['players'] if p['id'] != player_id]

        if room['players']:
            if room['host_id'] == player_id:
                new_host = room['players'][0]
                new_host['is_host'] = True
                room['host_id'] = new_host['id']
                self.broadcast_room_info(room_key)
        else:
            del self.rooms[room_key]

        del self.player_rooms[player_id]
        print(f"玩家 {player_id} 离开房间 {room_key}")

    def handle_start_game(self, player_id: str):
        if player_id not in self.player_rooms:
            return

        room_key = self.player_rooms[player_id]
        room = self.rooms[room_key]

        if room['host_id'] != player_id:
            return

        if len(room['players']) < 2:
            return

        room['game_port'] = random.randint(20000, 60000)

        for p in room['players']:
            socket_info = self.clients.get(p['id'])
            if socket_info:
                msg = Message.encode(MessageType.MATCH_START, {
                    'game_port': room['game_port'],
                    'players': [{'id': pl['id'], 'name': pl['name']} for pl in room['players']],
                    'host_id': room['host_id']
                })
                try:
                    socket_info[0].send(msg)
                except:
                    pass

        print(f"房间 {room_key} 游戏开始！端口: {room['game_port']}")

    def handle_list_rooms(self, client_socket):
        room_list = []
        for key, room in self.rooms.items():
            if len(room['players']) < 6:
                room_list.append({
                    'key': key,
                    'player_count': len(room['players']),
                    'host_name': room['players'][0]['name'] if room['players'] else '未知'
                })

        response = Message.encode(MessageType.ROOM_LIST, {
            'rooms': room_list
        })
        client_socket.send(response)

    def broadcast_room_info(self, room_key: str):
        room = self.rooms.get(room_key)
        if not room:
            return

        for p in room['players']:
            socket_info = self.clients.get(p['id'])
            if socket_info:
                msg = Message.encode(MessageType.ROOM_INFO, {
                    'room_key': room_key,
                    'players': [{'id': pl['id'], 'name': pl['name'], 'is_host': pl['id'] == room['host_id']} for pl in room['players']],
                    'host_id': room['host_id']
                })
                try:
                    socket_info[0].send(msg)
                except:
                    pass

    def stop(self):
        self.running = False
        if self.server_socket:
            self.server_socket.close()


if __name__ == '__main__':
    import sys

    port = 5556
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"无效端口: {sys.argv[1]}")

    server = LobbyServer(port=port)
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n大厅服务器关闭中...")
        server.stop()
