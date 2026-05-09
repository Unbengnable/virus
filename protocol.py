import json
from typing import Optional


class Message:
    @staticmethod
    def encode(msg_type: str, data=None) -> bytes:
        msg = {'type': msg_type}
        if data is not None:
            msg['data'] = data
        return json.dumps(msg, ensure_ascii=False).encode('utf-8')

    @staticmethod
    def decode(data: bytes) -> Optional[dict]:
        try:
            return json.loads(data.decode('utf-8'))
        except json.JSONDecodeError:
            return None


class MessageType:
    JOIN = 'join'
    LEAVE = 'leave'
    START_GAME = 'start_game'
    GAME_STATE = 'game_state'
    PLAY_CARD = 'play_card'
    DISCARD = 'discard'
    END_TURN = 'end_turn'
    GET_TARGETS = 'get_targets'
    TARGETS = 'targets'
    ACTION_RESULT = 'action_result'
    ERROR = 'error'
    GAME_OVER = 'game_over'
    PLAYER_LIST = 'player_list'
    CHAT = 'chat'

    # 匹配系统消息
    CREATE_ROOM = 'create_room'
    JOIN_ROOM = 'join_room'
    LEAVE_ROOM = 'leave_room'
    ROOM_INFO = 'room_info'
    MATCH_START = 'match_start'
    LIST_ROOMS = 'list_rooms'
    ROOM_LIST = 'room_list'
