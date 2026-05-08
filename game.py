import random
import uuid
from typing import Optional
from models import (
    Card, CardType, Color, OrganType, MedicalActionType,
    OrganState, Player, GameState
)


class VirusGame:
    def __init__(self):
        self.state = GameState()

    def create_deck(self) -> list:
        deck = []

        organ_map = {
            Color.RED: OrganType.HEART,
            Color.BLUE: OrganType.BRAIN,
            Color.GREEN: OrganType.BONE,
            Color.YELLOW: OrganType.STOMACH,
        }

        for color, organ_type in organ_map.items():
            for _ in range(5):
                deck.append(Card(
                    id=str(uuid.uuid4())[:8],
                    card_type=CardType.ORGAN,
                    color=color,
                    organ_type=organ_type
                ))

        deck.append(Card(
            id=str(uuid.uuid4())[:8],
            card_type=CardType.ORGAN,
            color=Color.RAINBOW,
            organ_type=OrganType.UNIVERSAL
        ))

        for color in [Color.RED, Color.BLUE, Color.GREEN, Color.YELLOW]:
            for _ in range(4):
                deck.append(Card(
                    id=str(uuid.uuid4())[:8],
                    card_type=CardType.VIRUS,
                    color=color
                ))

        deck.append(Card(
            id=str(uuid.uuid4())[:8],
            card_type=CardType.VIRUS,
            color=Color.RAINBOW
        ))

        for color in [Color.RED, Color.BLUE, Color.GREEN, Color.YELLOW]:
            for _ in range(5):
                deck.append(Card(
                    id=str(uuid.uuid4())[:8],
                    card_type=CardType.MEDICINE,
                    color=color
                ))

        deck.append(Card(
            id=str(uuid.uuid4())[:8],
            card_type=CardType.MEDICINE,
            color=Color.RAINBOW
        ))

        for _ in range(2):
            deck.append(Card(
                id=str(uuid.uuid4())[:8],
                card_type=CardType.MEDICAL_ACTION,
                color=Color.RAINBOW,
                medical_action=MedicalActionType.TRANSPLANT
            ))
        for _ in range(2):
            deck.append(Card(
                id=str(uuid.uuid4())[:8],
                card_type=CardType.MEDICAL_ACTION,
                color=Color.RAINBOW,
                medical_action=MedicalActionType.ORGAN_THIEF
            ))
        deck.append(Card(
            id=str(uuid.uuid4())[:8],
            card_type=CardType.MEDICAL_ACTION,
            color=Color.RAINBOW,
            medical_action=MedicalActionType.CONTAMINATION
        ))
        deck.append(Card(
            id=str(uuid.uuid4())[:8],
            card_type=CardType.MEDICAL_ACTION,
            color=Color.RAINBOW,
            medical_action=MedicalActionType.MEDICAL_ERROR
        ))
        for _ in range(3):
            deck.append(Card(
                id=str(uuid.uuid4())[:8],
                card_type=CardType.MEDICAL_ACTION,
                color=Color.RAINBOW,
                medical_action=MedicalActionType.LATEX_GLOVES
            ))

        deck.append(Card(
            id=str(uuid.uuid4())[:8],
            card_type=CardType.MEDICAL_ACTION,
            color=Color.RAINBOW,
            medical_action=MedicalActionType.LATEX_GLOVES
        ))

        deck.append(Card(
            id=str(uuid.uuid4())[:8],
            card_type=CardType.MEDICAL_ACTION,
            color=Color.RAINBOW,
            medical_action=MedicalActionType.LATEX_GLOVES
        ))

        random.shuffle(deck)
        return deck

    def add_player(self, player_id: str, name: str) -> Player:
        player = Player(id=player_id, name=name)
        self.state.players[player_id] = player
        return player

    def start_game(self):
        self.state.deck = self.create_deck()
        self.state.phase = "playing"
        self.state.turn_number = 1

        for player in self.state.players.values():
            for _ in range(3):
                if self.state.deck:
                    player.hand.append(self.state.deck.pop())

        player_ids = list(self.state.players.keys())
        self.state.current_turn = player_ids[0]

    def get_player(self, player_id: str) -> Optional[Player]:
        return self.state.players.get(player_id)

    def draw_card(self, player_id: str) -> Optional[Card]:
        player = self.get_player(player_id)
        if not player:
            return None
        if self.state.deck:
            card = self.state.deck.pop()
            player.hand.append(card)
            return card
        return None

    def get_current_player(self) -> Optional[Player]:
        if self.state.current_turn:
            return self.get_player(self.state.current_turn)
        return None

    def get_player_hand(self, player_id: str) -> list:
        player = self.get_player(player_id)
        if player:
            return player.hand
        return []

    def get_player_organs(self, player_id: str) -> list:
        player = self.get_player(player_id)
        if player:
            return player.organs
        return []

    def can_play_card(self, player_id: str, card_index: int, target: dict = None) -> tuple:
        player = self.get_player(player_id)
        if not player:
            return False, "玩家不存在"
        if self.state.current_turn != player_id:
            return False, "不是你的回合"
        if card_index < 0 or card_index >= len(player.hand):
            return False, "无效的手牌索引"

        card = player.hand[card_index]

        if card.card_type == CardType.ORGAN:
            return self.can_play_organ(player, card)
        elif card.card_type == CardType.VIRUS:
            return self.can_play_virus(player, card, target)
        elif card.card_type == CardType.MEDICINE:
            return self.can_play_medicine(player, card, target)
        elif card.card_type == CardType.MEDICAL_ACTION:
            return self.can_play_medical_action(player, card, target)

        return False, "无法出牌"

    def can_play_organ(self, player: Player, card: Card) -> tuple:
        if len(player.organs) >= 10:
            return False, "器官已满"

        has_same_color = any(
            o.card.color == card.color or card.color == Color.RAINBOW
            for o in player.organs
        )
        if has_same_color:
            return False, "已有相同颜色的器官"

        return True, "可以出牌"

    def can_play_virus(self, player: Player, card: Card, target: dict = None) -> tuple:
        if not target:
            return False, "需要指定目标"

        target_player_id = target.get('player_id')
        target_organ_index = target.get('organ_index')

        target_player = self.get_player(target_player_id)
        if not target_player:
            return False, "目标玩家不存在"

        if target_organ_index is None or target_organ_index < 0:
            return False, "需要指定目标器官"

        if target_organ_index >= len(target_player.organs):
            return False, "目标器官不存在"

        target_organ = target_player.organs[target_organ_index]

        if target_organ.is_immune:
            return False, "器官已免疫，无法被感染"

        if not self.colors_match(card.color, target_organ.card.color):
            return False, "颜色不匹配"

        return True, "可以出牌"

    def can_play_medicine(self, player: Player, card: Card, target: dict = None) -> tuple:
        if not target:
            return False, "需要指定目标"

        target_player_id = target.get('player_id')
        target_organ_index = target.get('organ_index')

        target_player = self.get_player(target_player_id)
        if not target_player:
            return False, "目标玩家不存在"

        if target_organ_index is None or target_organ_index < 0:
            return False, "需要指定目标器官"

        if target_organ_index >= len(target_player.organs):
            return False, "目标器官不存在"

        target_organ = target_player.organs[target_organ_index]

        if not self.colors_match(card.color, target_organ.card.color):
            return False, "颜色不匹配"

        return True, "可以出牌"

    def can_play_medical_action(self, player: Player, card: Card, target: dict = None) -> tuple:
        action = card.medical_action

        if action == MedicalActionType.LATEX_GLOVES:
            return True, "可以出牌"

        if action in [MedicalActionType.TRANSPLANT,
                      MedicalActionType.ORGAN_THIEF,
                      MedicalActionType.CONTAMINATION,
                      MedicalActionType.MEDICAL_ERROR]:
            if not target:
                return False, "需要指定目标"

        if action == MedicalActionType.TRANSPLANT:
            return self.can_transplant(player, target)
        elif action == MedicalActionType.ORGAN_THIEF:
            return self.can_organ_thief(player, target)
        elif action == MedicalActionType.CONTAMINATION:
            return self.can_contamination(player, target)
        elif action == MedicalActionType.MEDICAL_ERROR:
            return self.can_medical_error(player, target)

        return False, "无法出牌"

    def can_transplant(self, player: Player, target: dict) -> tuple:
        if len(self.state.players) < 2:
            return False, "需要至少2名玩家"

        donor_id = target.get('donor_id')
        donor_organ_index = target.get('donor_organ_index')
        recipient_id = target.get('recipient_id')

        if not donor_id or donor_organ_index is None:
            return False, "需要指定捐赠者器官"

        donor = self.get_player(donor_id)
        if not donor:
            return False, "捐赠者不存在"

        if donor_organ_index >= len(donor.organs):
            return False, "捐赠器官不存在"

        organ = donor.organs[donor_organ_index]

        if organ.is_immune:
            return False, "无法移植免疫器官"

        if recipient_id:
            recipient = self.get_player(recipient_id)
            if not recipient:
                return False, "接收者不存在"
            has_same_color = any(
                o.card.color == organ.card.color or organ.card.color == Color.RAINBOW
                for o in recipient.organs
            )
            if has_same_color:
                return False, "接收者已有相同颜色器官"

        return True, "可以出牌"

    def can_organ_thief(self, player: Player, target: dict) -> tuple:
        victim_id = target.get('victim_id')
        organ_index = target.get('organ_index')

        if not victim_id or organ_index is None:
            return False, "需要指定受害者器官"

        victim = self.get_player(victim_id)
        if not victim:
            return False, "受害者不存在"

        if organ_index >= len(victim.organs):
            return False, "器官不存在"

        organ = victim.organs[organ_index]

        if organ.is_immune:
            return False, "无法偷取免疫器官"

        has_same_color = any(
            o.card.color == organ.card.color or organ.card.color == Color.RAINBOW
            for o in player.organs
        )
        if has_same_color:
            return False, "你已有相同颜色器官"

        return True, "可以出牌"

    def can_contamination(self, player: Player, target: dict) -> tuple:
        victim_id = target.get('victim_id')
        if not victim_id:
            return False, "需要指定目标玩家"
        return True, "可以出牌"

    def can_medical_error(self, player: Player, target: dict) -> tuple:
        target_player_id = target.get('player_id')
        if not target_player_id:
            return False, "需要指定目标玩家"

        target_player = self.get_player(target_player_id)
        if not target_player:
            return False, "目标玩家不存在"

        return True, "可以出牌"

    def colors_match(self, card_color: Color, organ_color: Color) -> bool:
        if card_color == Color.RAINBOW or organ_color == Color.RAINBOW:
            return True
        return card_color == organ_color

    def play_card(self, player_id: str, card_index: int, target: dict = None) -> tuple:
        can_play, msg = self.can_play_card(player_id, card_index, target)
        if not can_play:
            return False, msg

        player = self.get_player(player_id)
        card = player.hand.pop(card_index)

        if card.card_type == CardType.ORGAN:
            return self.execute_play_organ(player, card)
        elif card.card_type == CardType.VIRUS:
            return self.execute_play_virus(player, card, target)
        elif card.card_type == CardType.MEDICINE:
            return self.execute_play_medicine(player, card, target)
        elif card.card_type == CardType.MEDICAL_ACTION:
            return self.execute_play_medical_action(player, card, target)

        return False, "未知错误"

    def execute_play_organ(self, player: Player, card: Card) -> tuple:
        organ_state = OrganState(card=card)
        player.organs.append(organ_state)
        self.check_win_condition()
        return True, f"放置了 {card.color.value} {card.organ_type.value}"

    def execute_play_virus(self, player: Player, card: Card, target: dict) -> tuple:
        target_player_id = target['player_id']
        target_organ_index = target['organ_index']
        target_player = self.get_player(target_player_id)
        target_organ = target_player.organs[target_organ_index]

        if target_organ.viruses >= 1 and target_organ.card.color == card.color:
            target_player.organs.pop(target_organ_index)
            self.state.discard.append(card)
            self.state.discard.append(target_organ.card)
            self.check_win_condition()
            return True, f"摧毁了 {target_player.name} 的 {target_organ.card.color.value} 器官"
        else:
            target_organ.viruses += 1
            return True, f"感染了 {target_player.name} 的 {target_organ.card.color.value} 器官"

    def execute_play_medicine(self, player: Player, card: Card, target: dict) -> tuple:
        target_player_id = target['player_id']
        target_organ_index = target['organ_index']
        target_player = self.get_player(target_player_id)
        target_organ = target_player.organs[target_organ_index]

        if target_organ.viruses > 0:
            target_organ.viruses -= 1
            self.state.discard.append(card)
            return True, f"治愈了 {target_player.name} 的 {target_organ.card.color.value} 器官"
        elif target_organ.vaccines == 0:
            target_organ.vaccines = 1
            return True, f"为 {target_player.name} 的 {target_organ.card.color.value} 器官添加了防护"
        elif target_organ.vaccines == 1:
            target_organ.vaccines = 2
            target_organ.is_immune = True
            self.state.discard.append(card)
            return True, f"{target_player.name} 的 {target_organ.card.color.value} 器官已免疫"
        else:
            return False, "器官已免疫"

    def execute_play_medical_action(self, player: Player, card: Card, target: dict) -> tuple:
        action = card.medical_action

        if action == MedicalActionType.TRANSPLANT:
            return self.execute_transplant(player, card, target)
        elif action == MedicalActionType.ORGAN_THIEF:
            return self.execute_organ_thief(player, card, target)
        elif action == MedicalActionType.CONTAMINATION:
            return self.execute_contamination(player, card, target)
        elif action == MedicalActionType.MEDICAL_ERROR:
            return self.execute_medical_error(player, card, target)
        elif action == MedicalActionType.LATEX_GLOVES:
            return self.execute_latex_gloves(player, card)

        return False, "无法执行"

    def execute_transplant(self, player: Player, card: Card, target: dict) -> tuple:
        donor_id = target['donor_id']
        donor_organ_index = target['donor_organ_index']
        recipient_id = target.get('recipient_id', player.id)

        donor = self.get_player(donor_id)
        recipient = self.get_player(recipient_id)

        organ = donor.organs.pop(donor_organ_index)
        recipient.organs.append(organ)

        self.state.discard.append(card)
        self.check_win_condition()
        return True, f"将器官移植给了 {recipient.name}"

    def execute_organ_thief(self, player: Player, card: Card, target: dict) -> tuple:
        victim_id = target['victim_id']
        organ_index = target['organ_index']

        victim = self.get_player(victim_id)
        organ = victim.organs.pop(organ_index)
        player.organs.append(organ)

        self.state.discard.append(card)
        self.check_win_condition()
        return True, f"偷取了 {victim.name} 的 {organ.card.color.value} 器官"

    def execute_contamination(self, player: Player, card: Card, target: dict) -> tuple:
        victim_id = target['victim_id']
        victim = self.get_player(victim_id)

        viruses_to_transfer = []
        for organ in player.organs:
            if not organ.is_immune and organ.viruses > 0:
                viruses_to_transfer.append((organ, organ.viruses))
                organ.viruses = 0

        for organ in victim.organs:
            if not organ.is_immune:
                organ.viruses += len(viruses_to_transfer)
                break

        self.state.discard.append(card)
        return True, f"将病毒传染给了 {victim.name}"

    def execute_medical_error(self, player: Player, card: Card, target: dict) -> tuple:
        target_player_id = target['player_id']
        target_player = self.get_player(target_player_id)

        player_organs = player.organs[:]
        player_organs_cards = [o.card for o in player_organs]

        target_organs = target_player.organs[:]
        target_organs_cards = [o.card for o in target_organs]

        player.organs[:] = target_organs
        target_player.organs[:] = player_organs

        self.state.discard.append(card)
        self.check_win_condition()
        return True, f"与 {target_player.name} 交换了所有器官"

    def execute_latex_gloves(self, player: Player, card: Card) -> tuple:
        for p in self.state.players.values():
            if p.id != player.id:
                self.state.discard.extend(p.hand)
                p.hand.clear()

        self.state.discard.append(card)
        return True, "强制所有其他玩家弃掉手牌"

    def discard_cards(self, player_id: str, card_indices: list) -> tuple:
        player = self.get_player(player_id)
        if not player:
            return False, "玩家不存在"
        if self.state.current_turn != player_id:
            return False, "不是你的回合"

        card_indices = sorted(card_indices, reverse=True)
        for idx in card_indices:
            if 0 <= idx < len(player.hand):
                card = player.hand.pop(idx)
                self.state.discard.append(card)

        return True, f"弃掉了 {len(card_indices)} 张牌"

    def next_turn(self, player_id: str) -> tuple:
        if self.state.current_turn != player_id:
            return False, "不是你的回合"

        player_ids = list(self.state.players.keys())
        current_index = player_ids.index(player_id)

        while True:
            next_index = (current_index + 1) % len(player_ids)
            next_player = self.state.players[player_ids[next_index]]
            if next_player.connected:
                break
            current_index = next_index

        self.state.current_turn = player_ids[next_index]
        self.state.turn_number += 1

        next_player = self.state.players[self.state.current_turn]
        while len(next_player.hand) < 3 and self.state.deck:
            next_player.hand.append(self.state.deck.pop())

        return True, f"轮到 {next_player.name}"

    def check_win_condition(self):
        for player in self.state.players.values():
            if len(player.organs) < 4:
                continue

            colors = set()
            all_healthy = True
            for organ in player.organs:
                if not organ.is_healthy():
                    all_healthy = False
                    break
                if organ.card.color == Color.RAINBOW:
                    continue
                if organ.card.color in colors:
                    break
                colors.add(organ.card.color)

            if all_healthy and len(colors) >= 4:
                self.state.winner = player.id
                self.state.phase = "game_over"
                return

        if not self.state.deck and all(len(p.hand) == 0 for p in self.state.players.values()):
            max_organs = 0
            winner_id = None
            for player in self.state.players.values():
                healthy_count = sum(1 for o in player.organs if o.is_healthy())
                if healthy_count > max_organs:
                    max_organs = healthy_count
                    winner_id = player.id
            if winner_id:
                self.state.winner = winner_id
                self.state.phase = "game_over"

    def get_valid_targets(self, player_id: str, card_index: int) -> list:
        player = self.get_player(player_id)
        if not player or card_index >= len(player.hand):
            return []

        card = player.hand[card_index]
        targets = []

        if card.card_type == CardType.VIRUS:
            for pid, p in self.state.players.items():
                if pid == player_id:
                    continue
                for idx, organ in enumerate(p.organs):
                    if not organ.is_immune and self.colors_match(card.color, organ.card.color):
                        targets.append({'player_id': pid, 'organ_index': idx, 'description': f"{p.name}的{organ.card.color.value}器官'"})

        elif card.card_type == CardType.MEDICINE:
            for pid, p in self.state.players.items():
                for idx, organ in enumerate(p.organs):
                    if self.colors_match(card.color, organ.card.color):
                        status = "健康" if organ.is_healthy() else "已感染"
                        immune = "已免疫" if organ.is_immune else ""
                        targets.append({'player_id': pid, 'organ_index': idx, 'description': f"{p.name}的{organ.card.color.value}器官({status}{immune})"})

        elif card.card_type == CardType.MEDICAL_ACTION:
            action = card.medical_action
            if action == MedicalActionType.LATEX_GLOVES:
                targets = [{'description': '强制所有其他玩家弃牌'}]

            elif action == MedicalActionType.TRANSPLANT:
                for pid, p in self.state.players.items():
                    for idx, organ in enumerate(p.organs):
                        if not organ.is_immune:
                            targets.append({'player_id': pid, 'organ_index': idx, 'description': f"从{p.name}移植{organ.card.color.value}器官'"})

            elif action == MedicalActionType.ORGAN_THIEF:
                for pid, p in self.state.players.items():
                    if pid == player_id:
                        continue
                    for idx, organ in enumerate(p.organs):
                        if not organ.is_immune:
                            targets.append({'player_id': pid, 'organ_index': idx, 'description': f"从{p.name}偷取{organ.card.color.value}器官'"})

            elif action == MedicalActionType.CONTAMINATION:
                for pid, p in self.state.players.items():
                    if pid != player_id:
                        targets.append({'player_id': pid, 'description': f"传染给{p.name}所有病毒'"})

            elif action == MedicalActionType.MEDICAL_ERROR:
                for pid, p in self.state.players.items():
                    if pid != player_id:
                        targets.append({'player_id': pid, 'description': f"与{p.name}交换器官'"})

        return targets
