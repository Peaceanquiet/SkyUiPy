import sys
from PyQt5 import QtWidgets
from skyclient import Ui_SkyClient
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import QObject, QThread, pyqtSignal
from PyQt5.QtWidgets import *
from SkylurkProtocol import *
from socket import *
#from threading import *

DHOST = 'localhost' # Default remote host where most, if not all servers are located.
#DHOST = 'isoptera.lcsc.edu'
DPORT = 5005 # Default port for SkyServer.
s = None

class Worker(QObject):        
    lurk_message = pyqtSignal(bytes)
    
class SocketHandler(QObject):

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
            self.Listen()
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
        print("Getting type")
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
                #print(f"received: {rectype}")

                if not rectype:
                    #print("Client disconnected...")
                    break

                packetType = rectype
                print(f"packet type: {packetType}")
                self.data_received.emit(bytes([packetType.value]))
                
                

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

    def handleData(packetType):
        pass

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