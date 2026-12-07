import sys
from PyQt5 import QtWidgets
from skyclient import Ui_SkyClient
from PyQt5.QtGui import QIcon, QPixmap
from PyQt5.QtCore import QObject, QThread, pyqtSignal, QThreadPool
from PyQt5.QtWidgets import *
from SkylurkProtocol import *
from socket import *
import struct
import warnings
warnings.filterwarnings("ignore", message=".*sipPyTypeDict.*")

# Icon attribution <a href="https://www.flaticon.com/free-icons/rpg" title="rpg icons">Rpg icons created by kliwir art - Flaticon</a>

#DHOST = 'localhost' # Default remote host where most, if not all servers are located.
DHOST = 'isoptera.lcsc.edu'
DPORT = 5005 # Default port for SkyServer.
#s = None

class SocketHandler(QObject):
    #data_received = LurkType
    data_received = QtCore.pyqtSignal(bytes)
    disconnected =pyqtSignal()
    connection_error = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.socket = None
        self.running = False

    @QtCore.pyqtSlot(str, int)
    def Connect(self, host, port):
        try:
            print(f"Connecting to {host}:{port}")
            
            self.socket = socket(AF_INET, SOCK_STREAM)
            print("socketed")
            try:
                self.socket.connect((host, port))
            except error as e:
                print(e)
            print("Connected")
            self.running = True
            print(f"Starting listen, running: {self.running}")
            #self.Listen()
            pool = QThreadPool.globalInstance()
            pool.start(self.Listen)
        except OSError as e:
            print("error...")
            print(str(e))
            self.connection_error.emit(str(e))
            self.Disconnect()
        
    def Disconnect(self):
        self.running = False
        if self.socket:
            self.socket.close()
            self.socket = None

    def getType(self, length):
        data = self.socket.recv(1, MSG_PEEK)

        if not data:
            print("No packet type")
            return None
        try:
            packetType = LurkType(data[0])
        except:
            print("Improper packet type")
            return None
        
        return packetType


    @QtCore.pyqtSlot()
    def Listen(self):

        while self.running:
            try:
                rectype = self.getType(1)

                if rectype is None:
                    print("Client disconnected...")
                    break

                packetLen = LurkTypeLen[rectype.name].value
                data = self.socket.recv(packetLen)

                if rectype == 1:
                    #print(f"rectype {rectype} message")
                    desclen = struct.unpack("<H", data[1:3])[0]
                    data += self.socket.recv(desclen)                

                if rectype == 7:
                    #print(f"rectype {rectype} Error")
                    desclen = struct.unpack("<H", data[2:4])[0]
                    data += self.socket.recv(desclen)
                
                if rectype == 9:
                    #print(f"rectype {rectype} Room")
                    desclen = struct.unpack("<H", data[35:37])[0]
                    data += self.socket.recv(desclen)

                if rectype == 10:
                    #print(f"rectype {rectype} Character")
                    desclen = struct.unpack("<H", data[46:48])[0]
                    data += self.socket.recv(desclen)

                if rectype == 11:
                    #print(f"rectype {rectype} Game")
                    desclen = struct.unpack("<H", data[5:7])[0]
                    data += self.socket.recv(desclen)
                    #print(desclen)

                if rectype == 13:
                    #print(f"rectype {rectype} Connection")
                    desclen = struct.unpack("<H", data[35:37])[0]
                    data += self.socket.recv(desclen)

                if rectype == 14:
                    #print(f"rectype {rectype} Version")
                    desclen = struct.unpack("<H", data[3:5])[0]
                    data += self.socket.recv(desclen)

                packet = data
                #packet = bytes([rectype.value]) + data
                #print(f"packet: {packet}")
                self.data_received.emit(packet)
                
            except OSError as e:
                print(str(e))
                break

        self.Disconnect()
        self.disconnected.emit()

    @QtCore.pyqtSlot(bytes)
    def Send(self, packet):
        if self.socket and self.running:
            try:
                self.socket.sendall(packet)
            except OSError as e:
                self.connection_error.emit(str(e))
                self.Disconnect()

    @QtCore.pyqtSlot()
    def Receive(self):
        pass

class SkyClientWindow(QtWidgets.QMainWindow):

    def __init__(self):
        QtWidgets.QMainWindow.__init__(self)
        self.setWindowIcon(QIcon("Skyrim_logo.png"))
        self.ui = Ui_SkyClient() # create generated ui instance
        self.ui.setupUi(self) # attach widgets to main window
        self.ui.Help_Button.clicked.connect(self.Help)          # Help Button
        self.ui.LeaveButton.clicked.connect(self.Leave)         # Leave Button
        self.ui.IP_Connect_Button.clicked.connect(self.Connect) # IP Connect Button
        self.ui.AutoJoinBattles.clicked.connect(self.AJB)       # AJB Checkbox
        self.ui.EnterButton.clicked.connect(self.Enter)         # Enter Button
        self.ui.MoveButton.clicked.connect(self.Move)           # Move Button
        self.ui.FightButton.clicked.connect(self.Fight)         # Fight Button
        self.ui.LootButton.clicked.connect(self.Loot)           # Loot Button
        self.ui.Send.clicked.connect(self.SendButton)           # Send Button
        self.OutputList = QtCore.QStringListModel()
        self.MessageList = QtCore.QStringListModel()
        self.CharactersList = QtCore.QStringListModel()
        self.ConnectionsList = QtCore.QStringListModel()
        self.ServerOnlyCommand = [LurkType.Error, LurkType.Accept, LurkType.Room, LurkType.Game, LurkType.Connection, LurkType.Version]
        self.ui.OutputListView.setModel(self.OutputList)
        self.ui.MessagingListView.setModel(self.MessageList)
        self.ui.Connections.setModel(self.ConnectionsList)
        self.ui.CharactersAndEnemiesListView.setModel(self.CharactersList)
        self.thread = QThread()
        self.socket_handler = SocketHandler()
        self.socket_handler.moveToThread(self.thread)
        self.thread.start()
        self.socket_handler.data_received.connect(self.handleData)
        self.threads = []
        self.ClientCharacter = None
        self.NameCheck = ""
        self.InitialCharacter = 0
        #self.ReceivedError = False
        
        goldico = QPixmap("Assets/coin.png")
        healthico = QPixmap("Assets/health.png")
        defnseico = QPixmap("Assets/shield.png")
        attackico = QPixmap("Assets/sword.png")
        regenico = QPixmap("Assets/potion.png")

        self.ui.Gold_Icon.setPixmap(goldico.scaled(self.ui.Gold_Icon.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
        self.ui.Health_Icon.setPixmap(healthico.scaled(self.ui.Health_Icon.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
        self.ui.Armor_Icon.setPixmap(defnseico.scaled(self.ui.Armor_Icon.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
        self.ui.AttackIcon.setPixmap(attackico.scaled(self.ui.AttackIcon.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
        self.ui.Regen_Icon.setPixmap(regenico.scaled(self.ui.Regen_Icon.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))

    def AppendOutputView(self, text : str):
        OL = self.OutputList
        row = OL.rowCount()
        OL.insertRow(row)
        OL.setData(OL.index(row), text)
        self.ui.OutputListView.scrollToBottom()

    def AppendMessageView(self, recpnt:str, text:str):
        ML = self.MessageList
        row = ML.rowCount()
        ML.insertRow(row)
        msg = f"[{recpnt}]: {text}"
        ML.setData(ML.index(row), msg)

    def AppendRoomView(self, text : str):
        CL = self.ConnectionsList
        row = CL.rowCount()
        CL.insertRow(row)
        CL.setData(CL.index(row), text)
        self.ui.Connections.scrollToTop()

    def AppendCharView(self, text: str):
        ML = self.MessageList
        row = ML.rowCount()
        ML.insertRow(row)
        ML.setData(ML.index(row), text)
        self.ui.Connections.scrollToTop()

    def UpdateCharacterInfo(self, info, desc):
        self.ui.Player_Name.setText(info[1].decode('utf-8'))
        self.ui.CharacterAttack.setText(str(info[3]))
        self.ui.Character_Armor.setText(str(info[4]))
        self.ui.Character_Regen.setText(str(info[5]))
        self.ui.Character_Health.setText(str(info[6]))
        self.ui.Character_Gold.setText(str(info[7]))
        self.ui.Player_Description.setText(desc)    

    def UpdateRoomInfo(self, info, desc):
        self.ui.Current_Room_Name.setText(str(info[2].decode('utf-8')))
        self.ui.Room_Number.setText(str(info[1]))
        self.ui.Room_Description.setText(desc)

    def UpdateConnections(self, connections):
        model = self.ConnectionsList
        #print(f"Connection: {connections}")
        connadd = []
        for conn in connections:
            if conn == connections[0]:
                pass
            if conn == connections[1]:
                connadd.append(conn)
            if conn == connections[2]:
                connadd.append(conn)
            if conn == connections[3]:
                pass
            if conn == connections[4]:
                connadd.append(conn)
                #connadd.append(conn)
            #model.append(conn)
        row = model.rowCount()
        text = f"([{connadd[0]}] - {connadd[1]})\n{connadd[2]}\n---------------------------------------------------------------"
        model.insertRow(row)
        model.setData(model.index(row), text)
        self.ui.Connections.scrollToTop()
        self.ui.Connections.update()

    def UpdateCharactersList(self, character):
        model = self.CharactersList
        charadd = []
        
        charadd.append(character[1])#[0]Name
        charadd.append(character[3])#[1]Attack
        charadd.append(character[4])#[2]Defense
        charadd.append(character[5])#[3]Regeneration
        charadd.append(character[6])#[4]Health
        charadd.append(character[7])#[5]Gold
        charadd.append(character[10])#[6]Description
        #self.modelClear(self.CharactersList)
        row = model.rowCount()

        text = f"{charadd[0]} [{row + 1}]\nHealth: {charadd[4]}\nA: {charadd[1]} D: {charadd[2]} R: {charadd[3]}\nGold: {charadd[5]}\n{charadd[6]}"
        model.insertRow(row)
        model.setData(model.index(row), text)
        self.ui.CharactersAndEnemiesListView.scrollToTop()
        self.ui.CharactersAndEnemiesListView.update()

    def handleData(self, packet):
        lurktype = LurkType(packet[0])
        #data = packet[1:]
        data = packet
        match lurktype:
            case 1:
                msg = struct.unpack(Lurk.Message.format, packet[:67])
                msglen = msg[1]
                msgRcpnt = msg[2].split(b'\0', 1)[0].decode('utf-8')
                msgSendr = msg[3].split(b'\0', 1)[0].decode('utf-8')
                eosnm = msg[4].split(b'\0', 1)[0].decode('utf-8')
                if msgSendr == "Server":
                    eosnm = ""

                message = packet[67:67 + msglen].decode('utf-8').strip()
                self.AppendMessageView(msgSendr, message)

            case 5:
                loots = struct.unpack(Lurk.Loot.format, packet)

            case 7:
                err = struct.unpack(Lurk.Error.format, packet[:4])
                msg = packet[4:].decode('utf-8')
                print(f"       Type: {err[0]}")
                print(f" Error Code: {err[1]}")
                print(f"Message Len: {err[2]}")
                print(f"    Message: {msg}")
                print("TODO: HANDLE ERRORS")
                #self.ReceivedError = True
                self.AppendOutputView(f"Error[{err[1]}]: {msg}")

            case 8:
                acpt = struct.unpack(Lurk.Accept.format, data)
                acptype = acpt[1]
                print(f"Server accepted type: {acptype}")

            case 9:
                room = struct.unpack(Lurk.Room.format, packet[:37])
                desc = packet[37:].decode('utf-8')
                self.UpdateRoomInfo(room, desc)

            case 10:
                self.modelClear(self.CharactersList)
                chrctr = struct.unpack(Lurk.Character.format, packet[:48])
                lstchr = []
                for item in chrctr:
                    if(item == chrctr[1]):
                        item = chrctr[1].decode('utf-8').rstrip('\x00').strip()
                    lstchr.append(item)

                desc = packet[48:].decode('utf-8')
                lstchr.append(desc)

                if(lstchr[1].lower() == self.NameCheck.lower()):
                    self.UpdateCharacterInfo(chrctr, desc)
                else:
                    self.UpdateCharactersList(lstchr)

            case 11:
                gme = struct.unpack(Lurk.Game.format, data[:7])
                InitPoints = gme[0]
                StatLimit = gme[1]
                DescLen = gme[2]
                Description = data[6:6 + DescLen].decode('utf-8')
                self.AppendOutputView(Description)
                self.AppendOutputView(f"Initial Points: {InitPoints}")
                self.AppendOutputView(f"    Stat Limit: {StatLimit}")
                self.AppendOutputView("To add your character type: '/Character Name Attack Defense Regen Description'")
                #TODO Add alternate methods to append character info such as 1 by 1, or /Attack #,
                # etc. for a more versatile client.  

            case 13:
                cnct = struct.unpack(Lurk.Connection.format, packet[:37])
                connection = []
                for item in cnct:
                    connection.append(item)
                desc = packet[37:].decode('utf-8')
                connection[2] = connection[2].decode('utf-8').rstrip('\x00').strip()
                connection.append(desc)
                self.UpdateConnections(connection)

            case 14:
                vrsn = struct.unpack(Lurk.Version.format, packet)
                self.AppendOutputView(f"Version {vrsn[1]}.{vrsn[2]}")
                self.AppendOutputView(f"{vrsn[3]} Extensions")

            case _:
                print(f"Unhandled Type: {lurktype}")

    def SendMessage(self, recipient:str, sender:str, message :str):
        None

    def FindCommand(self, command : str):
        command = command.upper()
        match command:
            case "/MESSAGE":
                return LurkType.Message

            case "/CHANGEROOM":
                return LurkType.Changeroom

            case "/FIGHT":
                return LurkType.Fight

            case "/PVPFIGHT":
                return LurkType.PvPFight

            case "/LOOT":
                return LurkType.Loot

            case "/START":
                return LurkType.Start

            case "/ERROR":
                return LurkType.Error

            case "/ACCEPT":
                return LurkType.Accept

            case "/ROOM":
                return LurkType.Room

            case "/CHARACTER":
                return LurkType.Character

            case "/GAME":
                return LurkType.Game

            case "/LEAVE":
                return LurkType.Leave

            case "/CONNECTION":
                return LurkType.Connection

            case "/VERSION":
                return LurkType.Version

    def checkCharacterInput(self, CharacterInfo : list):
        incorrect = False
        try:
            CharacterInfo[2] = int(CharacterInfo[2])
            CharacterInfo[3] = int(CharacterInfo[3])
            CharacterInfo[4] = int(CharacterInfo[4])
        except:
            pass
        for item in CharacterInfo:
            if type(CharacterInfo[2]) != int or type(CharacterInfo[3]) != int or type(CharacterInfo[4]) != int:
                incorrect = True

        if incorrect == True:
            self.AppendOutputView("Make sure integers are used for character stats.")

    def UpdateClientCharacter(self, character : list):
        if self.ClientCharacter is None:
            self.ClientCharacter = []
            for char in character:
                self.ClientCharacter.append(char)

        print(f"Updated Character: {self.ClientCharacter}")

    def sendCharacterPacket(self, character : list):
        character[0] = 10
        character.insert(2, 255)# Flags
        character.insert(6, 100) # Health
        character.insert(7, 0) # Gold
        character.insert(8, 0) # Room
        character.insert(9, len(character[9]))
        self.UpdateClientCharacter(character)
        #Findme
        packet = struct.pack(Lurk.Character.format + str(character[9]) + "s", 
                    character[0],# Type 
                    character[1].encode('utf-8'),# Name
                    character[2],# Flags
                    character[3],# Attack
                    character[4],# Defense
                    character[5],# Regen
                    character[6],# Health
                    character[7],# Gold
                    character[8],# CurrRoom
                    character[9],# Desclen
                    character[10].encode('utf-8'))# Description
        
        
        self.AppendOutputView(f"sending...{character}")
        self.socket_handler.Send(packet)

    def SendStart(self):
        packet = struct.pack(Lurk.Start.format, 6)
        self.socket_handler.Send(packet)
        self.AppendOutputView("Starting Game...")
        self.ui.Command_Input.clear()

    def modelClear(self, model):
        model.removeRows(0, model.rowCount())

    def ClearRoomInfo(self):
        ui = self.ui
        ui.Current_Room_Name.clear()
        ui.Room_Number.clear()
        ui.Room_Description.clear()

    def ClearUIInfo(self):
        ui = self.ui
        ui.Character_Armor.setText("Character Armor")
        ui.Character_Gold.setText("Character Gold")
        ui.Character_Health.setText("Character Health")
        ui.Character_Regen.setText("Character Regen")
        ui.CharacterAttack.setText("Character Attack")
        ui.Player_Name.setText("Character Name")
        ui.Player_Description.setText("Character Description")
        ui.Room_Description.setText("Room Description")
        ui.Room_Number.setText("Room #")
        ui.Current_Room_Name.setText("Room Name")
        self.modelClear(self.OutputList)
        self.modelClear(self.MessageList)
        self.modelClear(self.CharactersList)
        self.modelClear(self.ConnectionsList)

    def ParseIP(self):
        input = self.ui.IP_Input.toPlainText()
        colon = False
        index = None
        for i, char in enumerate(input):
            if char == ":":
                index = i
                colon = True
        l = None
        r = None

        if input == "":
            input = f"{DHOST}:{DPORT}"
            self.AppendOutputView(f"Connecting to: {input}")
            self.socket_handler.Connect(DHOST, DPORT)
        elif colon == True:
            l = input[:index]
            r = int(input[index+1:])
            self.socket_handler.Connect(l,r)
        else:
            self.socket_handler.Connect(DHOST, int(input))

    def FightEnemy(self):
        self.modelClear(self.CharactersList)
        packet = struct.pack(Lurk.Fight.format, 3)
        self.socket_handler.Send(packet)

    def PvPFightEnemy(self, enemy):
        packet = struct.pack(Lurk.Fight.format, enemy.encode('utf-8'))
        self.socket_handler.Send(packet)

    def LootEnemy(self, enemy : str):
        self.modelClear(self.CharactersList)
        print(f"enemy: {enemy}")
        try:
            enemy = int(enemy)
        except:
            pass
        if type(enemy) == int:
            print(f"{enemy} is an int")
            enemy = str(enemy)
        packet = struct.pack(Lurk.Loot.format, 5, enemy.encode('utf-8'))
        self.socket_handler.Send(packet)

    def ParseInput(self, input : str ):
        if not input:
            return 
        input = input.strip()
        input = input.split()
        command = None
        output = []
        desc = ""
        for index, arg in enumerate(input):
            if arg == input[0]:
                if arg.startswith('/'):
                    targ = self.FindCommand(arg)
                    for cmd in self.ServerOnlyCommand:
                        if targ == cmd:
                            try:
                                self.AppendOutputView(f"{targ.name} is a server only command")
                                self.ui.Command_Input.clear()
                                self.ui.Command_Input.setFocus()
                                self.ui.Command_Input.moveCursor()
                                return
                            except:
                                self.AppendOutputView(f"{targ} is not a lurk type.")
                                self.ui.Command_Input.clear()
                                self.ui.Command_Input.setFocus()
                                self.ui.Command_Input.moveCursor()

                                return
                    try:
                        output.append(targ.name)
                        command = targ
                    
                    except:
                        self.AppendOutputView(f"No such command: {arg}")
                        self.ui.Command_Input.clear()
                        self.ui.Command_Input.setFocus()
                        self.ui.Command_Input.moveCursor()
                        return
                    
            else:
                try:
                    if command == 10 and index >= 5:
                        desc += f"{arg} "
                    else:
                        output.append(arg)
                except:
                    pass
        if command == 1:# Message
            pass
        if command == 2:# Changeroom
            packet = struct.pack(Lurk.Changeroom.format, targ, int(output[1]))
            #if self.ReceivedError == True:
            #    self.ReceivedError = False
            #else:
            self.ClearRoomInfo()
            self.socket_handler.Send(packet)
            self.ui.Command_Input.clear()
            self.modelClear(self.ConnectionsList)
            self.modelClear(self.CharactersList)

        if command == 3:# Fight
            self.FightEnemy()

        if command == 4:# PvP Fight
            self.PvPFightEnemy(output[1])
            pass
        if command == 5:# Loot
            print(output)
            self.LootEnemy(output[1])

        if command == 6:# Start
            self.SendStart()
        if command == 10:# Character
            try:
                self.NameCheck = output[1]
                self.InitialCharacter = 1
                output.append(desc.strip())
                self.checkCharacterInput(output)
                self.sendCharacterPacket(output)
                self.ui.Command_Input.clear()
            except:
                self.ui.Command_Input.clear()
        if command == 12:# Leave
            pass

#   character[0] = 10
#   character.insert(2, 255)# Flags
#   character.insert(6, 100) # Health
#   character.insert(7, 0) # Gold
#   character.insert(8, 0) # Room
#   character.insert(9, len(character[9]))
#   self.UpdateClientCharacter(character)

#   packet = struct.pack(Lurk.Character.format + str(character[9]) + "s", 
#       character[0],# Type 
#       character[1].encode('utf-8'),# Name
#       character[2],# Flags
#       character[3],# Attack
#       character[4],# Defense
#       character[5],# Regen
#       character[6],# Health
#       character[7],# Gold
#       character[8],# CurrRoom
#       character[9],# Desclen
#       character[10].encode('utf-8'))# Description        
#   self.AppendOutputView(f"sending...{character}")
#   self.socket_handler.Send(packet)
# Message format BH32s30s2s
# Type - B
# Message Length - H
# Recipient - 32s
# Sender - 30s
# End of Sender's name or Narration Marker - 2s
# Message
# packet = struct.pack(f"BH{len(recipient)}s{len(sender)}s,)
    def ParseMessage(self, text):
        
        try:
            sender = self.ClientCharacter[1]
        except:#Should only happen when not in character
            sender = "Brian"
        atWho = text.split()[0]
        message = ""
        to = atWho.split()[0]
        rcpnt = None
        if atWho.startswith('@'):
            print(f"Going to {atWho}")
            atWho = atWho[1:]
            msg = text.split()[1:]


        else:
            atWho = "all"
            
        print(f"atWho after ifelse: {atWho}")
        for word in msg:
            message += f"{word} "
        message = message.strip()
        #msgview = f"[{sender}] - {atwho} {message}"
        print(atWho)
        mlen = len(message)
        packet = struct.pack(Lurk.Message.cformat+str(len(message))+"s", 1, mlen, atWho.encode('utf-8'), sender.encode('utf-8'), message.encode('utf-8'))
        #packet = struct.pack(f"BH{len(atwho)}s{len(sender)}s{len(message)}s", 1, len(message), atwho.encode('utf-8'), sender.encode('utf-8'), message.encode('utf-8'))
        print(f"Sending: {packet}")
        self.AppendMessageView(sender, message)
        self.socket_handler.Send(packet)        
        self.ui.Message_Input.clear()

    
    def Help(self):
        self.AppendOutputView("Pressed Help")
        
    def Leave(self):
        #send leave protocol
        packet = struct.pack(Lurk.Leave.format, 12)
        self.socket_handler.Send(packet)
        self.ClearUIInfo()
        self.socket_handler.Disconnect()
        self.InitialCharacter = 0
        self.NameCheck = ""
        self.ClientCharacter = None
        
        #self.AppendOutputView("Pressed Leave")

    def Connect(self):
        try:
            self.ParseIP()
            self.ui.IP_Input.clear()
        except error as e:
            self.AppendOutputView(e)
    def AJB(self):
            if self.ui.AutoJoinBattles.isChecked():
                self.AppendOutputView("Auto Join Battles True")
                Lurk.Character.Flags
            else:
                self.AppendOutputView("Auto Join Battles False")
    
    def Enter(self):
        # Get Text Field Text
        iText = self.ui.Command_Input.toPlainText()
        self.ParseInput(iText)
        # Parse Text
        #self.AppendOutputView(iText)

    def Move(self):
        # Get value of highlighted row
        self.AppendOutputView("Pressed Move")

    def Fight(self):
        self.FightEnemy()

    def Loot(self):
        self.AppendOutputView("Pressed Loot")

    def CharEnmyAbout(self):
        self.AppendOutputView("Pressed About Enemy/Character")
    
    def SendButton(self):
        iText = self.ui.Message_Input.toPlainText()
        self.ParseMessage(iText)
    

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    mainWindow = SkyClientWindow()
    mainWindow.show()
    sys.exit(app.exec_())