from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import uuid


class CardType(Enum):
    ORGAN = "organ"
    VIRUS = "virus"
    MEDICINE = "medicine"
    MEDICAL_ACTION = "medical_action"


class Color(Enum):
    RED = "red"
    BLUE = "blue"
    GREEN = "green"
    YELLOW = "yellow"
    RAINBOW = "rainbow"


class OrganType(Enum):
    HEART = "heart"
    BRAIN = "brain"
    BONE = "bone"
    STOMACH = "stomach"
    UNIVERSAL = "universal"


class MedicalActionType(Enum):
    TRANSPLANT = "transplant"
    ORGAN_THIEF = "organ_thief"
    CONTAMINATION = "contamination"
    MEDICAL_ERROR = "medical_error"
    LATEX_GLOVES = "latex_gloves"


@dataclass
class Card:
    id: str
    card_type: CardType
    color: Color
    organ_type: Optional[OrganType] = None
    medical_action: Optional[MedicalActionType] = None

    def __post_init__(self):
        if self.id is None:
            self.id = str(uuid.uuid4())[:8]

    def to_dict(self):
        return {
            'id': self.id,
            'card_type': self.card_type.value,
            'color': self.color.value,
            'organ_type': self.organ_type.value if self.organ_type else None,
            'medical_action': self.medical_action.value if self.medical_action else None,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            id=data['id'],
            card_type=CardType(data['card_type']),
            color=Color(data['color']),
            organ_type=OrganType(data['organ_type']) if data.get('organ_type') else None,
            medical_action=MedicalActionType(data['medical_action']) if data.get('medical_action') else None,
        )


@dataclass
class OrganState:
    card: Card
    vaccines: int = 0
    viruses: int = 0
    is_immune: bool = False

    def is_healthy(self) -> bool:
        if self.is_immune:
            return True
        if self.viruses > 0:
            return False
        return True

    def to_dict(self):
        return {
            'card': self.card.to_dict(),
            'vaccines': self.vaccines,
            'viruses': self.viruses,
            'is_immune': self.is_immune,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            card=Card.from_dict(data['card']),
            vaccines=data['vaccines'],
            viruses=data['viruses'],
            is_immune=data['is_immune'],
        )


@dataclass
class Player:
    id: str
    name: str
    hand: list = field(default_factory=list)
    organs: list = field(default_factory=list)
    connected: bool = True

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'hand': [c.to_dict() for c in self.hand],
            'organs': [o.to_dict() for o in self.organs],
            'connected': self.connected,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            id=data['id'],
            name=data['name'],
            hand=[Card.from_dict(c) for c in data['hand']],
            organs=[OrganState.from_dict(o) for o in data['organs']],
            connected=data['connected'],
        )


@dataclass
class GameState:
    players: dict = field(default_factory=dict)
    deck: list = field(default_factory=list)
    discard: list = field(default_factory=list)
    current_turn: Optional[str] = None
    phase: str = "waiting"
    winner: Optional[str] = None
    turn_number: int = 0

    def to_dict(self):
        return {
            'players': {pid: p.to_dict() for pid, p in self.players.items()},
            'deck_count': len(self.deck),
            'discard': [c.to_dict() for c in self.discard],
            'current_turn': self.current_turn,
            'phase': self.phase,
            'winner': self.winner,
            'turn_number': self.turn_number,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            players={pid: Player.from_dict(p) for pid, p in data['players'].items()},
            deck=[],
            discard=[Card.from_dict(c) for c in data['discard']],
            current_turn=data['current_turn'],
            phase=data['phase'],
            winner=data['winner'],
            turn_number=data['turn_number'],
        )
