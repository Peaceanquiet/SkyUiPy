import sys
from PyQt5 import QtWidgets
from skyclient import Ui_SkyClient
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import QObject, QThread, pyqtSignal, QThreadPool
from PyQt5.QtWidgets import *
from SkylurkProtocol import *
from socket import *
import struct

#from threading import *

#DHOST = 'localhost' # Default remote host where most, if not all servers are located.
DHOST = 'isoptera.lcsc.edu'
DPORT = 5005 # Default port for SkyServer.
s = None

class Worker(QObject):        
    lurk_message = pyqtSignal(bytes)
    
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
        data = self.socket.recv(1)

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
                data = self.socket.recv(packetLen - 1)

                if rectype == 1:
                    #print(f"rectype {rectype} message")
                    desclen = struct.unpack("<H", data[0:2])[0]
                    data += self.socket.recv(desclen)

                if rectype == 7:
                    #print(f"rectype {rectype} Error")
                    desclen = struct.unpack("<H", data[1:3])[0]
                    data += self.socket.recv(desclen)
                
                if rectype == 9:
                    #print(f"rectype {rectype} Room")
                    desclen = struct.unpack("<H", data[34:36])[0]
                    data += self.socket.recv(desclen)

                if rectype == 10:
                    #print(f"rectype {rectype} Character")
                    desclen = struct.unpack("<H", data[45:47])[0]
                    data += self.socket.recv(desclen)

                if rectype == 11:
                    #print(f"rectype {rectype} Game")
                    desclen = struct.unpack("<H", data[4:6])[0]
                    print(f"game desc_len: {desclen}")
                    data += self.socket.recv(desclen)
                    #print(desclen)

                if rectype == 13:
                    #print(f"rectype {rectype} Connection")
                    desclen = struct.unpack("<H", data[34:36])[0]
                    data += self.socket.recv(desclen)

                if rectype == 14:
                    #print(f"rectype {rectype} Version")
                    desclen = struct.unpack("<H", data[2:4])[0]
                    print(f"version desc_len: {desclen}")
                    data += self.socket.recv(desclen)

                packet = bytes([rectype.value]) + data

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
        self.ui.RoomAboutButton.clicked.connect(self.RmAbout)   # About (Room) Button
        self.ui.FightButton.clicked.connect(self.Fight)         # Fight Button
        self.ui.LootButton.clicked.connect(self.Loot)           # Loot Button
        self.ui.AboutButton.clicked.connect(self.CharEnmyAbout) # About (Char/Enmy) Button
        self.ui.Send.clicked.connect(self.SendButton)           # Send Button
        self.OutputList = QtCore.QStringListModel()
        self.MessageList = QtCore.QStringListModel()
        self.ConnectionsList = QtCore.QStringListModel()
        self.ServerOnlyCommand = [LurkType.Error, LurkType.Accept, LurkType.Room, LurkType.Game, LurkType.Connection, LurkType.Version]
        self.ui.OutputListView.setModel(self.OutputList)
        self.ui.MessagingListView.setModel(self.MessageList)
        self.ui.Connections.setModel(self.ConnectionsList)
        self.thread = QThread()
        self.socket_handler = SocketHandler()
        self.socket_handler.moveToThread(self.thread)
        self.thread.start()
        self.socket_handler.data_received.connect(self.handleData)
        self.threads = []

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

    def handleData(self, packet):
        lurktype = LurkType(packet[0])
        data = packet[1:]
        print(f"lurktype: {lurktype}")
        print(f"data: {data}")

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

                print(f"   Message length: {msglen}")
                print(f"Message Recipient: {msgRcpnt}")
                print(f"   Message Sender: {msgSendr}")
                print(f"    Message eosnm: {eosnm}")
                print(f"          Message: {message}")
                self.AppendMessageView(msgSendr, message)

            case 2:
                Chngrm = struct.unpack(Lurk.Changeroom.format, packet)

            case 3:
                fite = struct.unpack(Lurk.Fight.format, packet)

            case 4:
                pvp = struct.unpack(Lurk.PvPFight.format, packet)

            case 5:
                loots = struct.unpack(Lurk.Loot.format, packet)

            case 6:
                startl = struct.unpack(Lurk.Start.format, packet)

            case 7:
                err = struct.unpack(Lurk.Error.format, packet)

            case 8:
                acpt = struct.unpack(Lurk.Accept.format, packet)

            case 9:
                rm = struct.unpack(Lurk.Room.format, packet)

            case 10:
                chrctr = struct.unpack(Lurk.Character.format, packet)

            case 11:
                gme = struct.unpack(Lurk.Game.format, data[:6])
                InitPoints = gme[0]
                StatLimit = gme[1]
                DescLen = gme[2]
                Description = data[6:6 + DescLen].decode('utf-8')
                self.AppendOutputView(Description)
                self.AppendOutputView(f"Initial Points: {InitPoints}")
                self.AppendOutputView(f"    Stat Limit: {StatLimit}")

            case 12:
                lve = struct.unpack(Lurk.Leave.format, packet)

            case 13:
                cnct = struct.unpack(Lurk.Connection.format, packet)

            case 14:
                vrsn = struct.unpack(Lurk.Version.format, packet)
                self.AppendOutputView(f"Version {vrsn[1]}.{vrsn[2]}")
                self.AppendOutputView(f"{vrsn[3]} Extensions")
                #if vrsn[3] < 0:
                #   for enumerate vrsn[3]:
                #       print(extension)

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

    def ParseInput(self, input : str ):
        if not input:
            print("No input")
            return 
        input = input.strip()
        input = input.split()
        
        for index, arg in enumerate(input):
            if arg == input[0]:
                if arg.startswith('/'):
                    targ = self.FindCommand(arg)
                    for cmd in self.ServerOnlyCommand:
                        if targ == cmd:
                            try:
                                self.AppendOutputView(f"{targ.name} is a server only command")
                            except:
                                self.AppendOutputView(f"{targ} is not a lurk type.")
                    try:
                        print(f"Command: {targ.name}")
                    except:
                        print(f"Bad Command")
            else:
                print(f"Arg-{index}: {arg}")
        self.ui.Command_Input.clear()
            
    def Help(self):
        self.AppendOutputView("Pressed Help")
        

    def Leave(self):
        #send leave protocol
        self.socket_handler.Disconnect()
        
        #self.AppendOutputView("Pressed Leave")

    def Connect(self):
        input = self.ui.IP_Input.toPlainText()
        self.AppendOutputView(input)
        self.socket_handler.Connect(DHOST, DPORT)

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
        self.AppendOutputView(iText)

    def Move(self):
        self.AppendOutputView("Pressed Move")

    def RmAbout(self):
        self.AppendOutputView("Pressed Room About")

    def Fight(self):
        self.AppendOutputView("Pressed Fight")

    def Loot(self):
        self.AppendOutputView("Pressed Loot")

    def CharEnmyAbout(self):
        self.AppendOutputView("Pressed About Enemy/Character")
    
    def SendButton(self):
        self.AppendOutputView("Pressed Send")
    

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    mainWindow = SkyClientWindow()
    mainWindow.show()
    sys.exit(app.exec_())