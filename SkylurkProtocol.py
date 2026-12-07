#from socket import *
#from struct import *
from PyQt5 import QtCore
from struct import *
from enum import IntEnum
#  1 - Message
#  2 - Changeroom
#  3 - Fight
#  4 - PvPFight
#  5 - Loot
#  6 - Start
#  7 - Error
#  8 - Accept
#  9 - Room
# 10 - Character
# 11 - Game
# 12 - Leave
# 13 - Connection
# 14 - Version

LurkType = IntEnum('LurkType', [('Message', 1), ('Changeroom', 2), ('Fight', 3), ('PvPFight', 4), ('Loot', 5),
                             ('Start', 6), ('Error', 7), ('Accept', 8), ('Room', 9), ('Character', 10),
                             ('Game', 11), ('Leave', 12), ('Connection', 13), ('Version', 14)])

LurkTypeLen = IntEnum('LurkTypeLength', [('Message', 67), ('Changeroom', 3), ('Fight', 1), ('PvPFight', 33),
                             ('Loot', 33), ('Start', 1),('Error', 4), ('Accept', 2),
                             ('Room', 37), ('Character', 48), ('Game', 7), ('Leave', 1),
                             ('Connection', 37), ('Version', 5)])

class Lurk:
    class Message:
        Type = LurkType.Message # 1
        format = "<BH32s30s2s"
        cformat = "<BH32s32s"
        
        def __init__(self, Recipient : str, Sender : str, EOSNM : str, Message_Len : int):
            self.format = format
            self.Message_Len = Message_Len
            self.Recipient = Recipient
            self.Sender = Sender
            self.EOSNM = EOSNM

    class Changeroom:
        Type = LurkType.Changeroom # 2
        format = "<BH"


        def __init__(self, RoomNum : int):
            self.RoomNum = RoomNum
            self.format = format

    class Fight:
        Type = LurkType.Fight # 3
        format = "<B"
        def __init(self):
            self.format = format

    class PvPFight:
        Type = LurkType.PvPFight # 4
        format = "<B32s"

        def __init__(self, Recipient : str):
            self.Recipient = Recipient
            self.format = format

    class Loot:
        Type = LurkType.Loot # 5
        format = "<B32s"

        def __init__(self, Recipient : str):
            self.Recipient = Recipient
            self.format = format

    class Start:
        Type = LurkType.Start # 6
        format = "<B"

        def __init(self):
            self.format = format

    class Error:
        Type = LurkType.Error # 7
        format = "<BBH"

        def __init__(self, ErrorCode : int, MsgLength : int, Message : str):
            self.ErrorCode = ErrorCode
            self.MsgLength = MsgLength
            self.Message = Message
            self.format = format
    class Accept:
        Type = LurkType.Accept # 8
        format = "<BB"

        def __init__(self, Action : str):
            self.Action = Action
            self.format = format

    class Room:
        Type = LurkType.Room # 9
        format = "<BH32sH"

        def __init__(self, RoomNum : int, RoomName : str, DescLen : int, RoomDesc : str):
            self.RoomNum = RoomNum
            self.RoomName = RoomName
            self.DescLen = DescLen
            self.RoomDesc = RoomDesc
            self.format = format

    class Character:
        Type = LurkType.Character # 10
        format = "<B32sBHHHhHHH"

        Name = ""
        Flags = 0
        Attack = 0
        Defense = 0
        Regen = 0
        Gold = 0
        CurrRoom = 0
        DescLen = 0
        PlayerDesc = ""
        
        def __init__(self,
                     Name : str,
                     Flags : bytes,
                     Attack : int,
                     Defense : int,
                     Regen : int,
                     Health : int,
                     Gold : int,
                     CurrRoom : int,
                     DescLen : int,
                     PlayerDesc : str):
            self.Name = Name
            self.Flags = Flags
            self.Attack = Attack
            self.Defense = Defense
            self.Regen = Regen
            self.Health = Health
            self.Gold = Gold
            self.CurrRoom = CurrRoom
            self.DescLen = DescLen
            self.PlayerDesc = PlayerDesc
            self.format = format

    class Game:
        Type = LurkType.Game # 11
        format = "<BHHH"

        def __init__(self, 
                     InitPts : int,
                     StatLimit : int,
                     DescLen : int,
                     GameDesc : str):
            self.InitPts = InitPts
            self.StatLimit = StatLimit
            self.DescLen = DescLen
            self.GameDesc = GameDesc
            self.format = format

    class Leave:
        Type = LurkType.Leave # 12
        format = "<B"

    class Connection:
        Type = LurkType.Connection # 13
        format = "<BH32sH"

        def __init__(self,
                     RoomNum : int,
                     RoomName : str,
                     DescLen : int,
                     RoomDesc : str):
            self.RoomNum = RoomNum
            self.RoomName = RoomName
            self.DescLen = DescLen
            self.RoomDesc = RoomDesc
            self.format = format

    class Version:
        Type = LurkType.Version # 14
        format = "<BBBBB"

        def __init__(self,
                     VerMaj : int,
                     VerMin : int,
                     ExtSize : int,
                     ExtList : str):
            self.VerMaj = VerMaj
            self.VerMin = VerMin
            self.ExtSize = ExtSize
            self.ExtList = ExtList
            self.format = format
            
# Character Flags
# C_ALIVE    - 0x80
# C_JOIN     - 0x40
# C_MONSTER  - 0x20
# C_STARTED  - 0x10
# C_READY    - 0x08
# C_RESERVED - 0x07

# Format - First Character
# --------------------------------------------------------------
# - Character  -  Byte Order            -   Size   - Alignment -
# --------------------------------------------------------------
# - @          - native                 - native   - native    -
# --------------------------------------------------------------
# - =          - native                 - standard - none      -
# --------------------------------------------------------------
# - <          - little-endian          - standard - none      -
# --------------------------------------------------------------
# - >          - big-endian             - standard - none      -
# --------------------------------------------------------------
# - !          - network (= big-endian) - standard - none      -
# --------------------------------------------------------------

# Format - Type Codes
# -------------------------------------------------
# - Format             - C Type            - Python Type - Standard Size -
# -------------------------------------------------
# - unsigned long long - bytes of length 1 - 15          - 

# 