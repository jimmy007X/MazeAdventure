from PySide6 import QtWidgets, QtCore, QtGui

import maya.OpenMayaUI as omui
from shiboken6 import wrapInstance
from .MazeMiniMap import MazeMiniMap
import maya.cmds as cmds
import random

def get_maya_window():
    ptr = omui.MQtUtil.mainWindow()
    return wrapInstance(int(ptr), QtWidgets.QWidget)

class MazeCore:
    def __init__(self):
        self.maze = []
        self.player = None
        self.goal = None
        self.start = (0, 0)
        self.end = None
        self.cell_size = 2
        self.wall_height = 3
        self.maze_group = "Maze_Group"
        self.camera = None
        self.on_player_moved = None 

    def generate_maze(self, rows, cols, wall_h, seed=None):
        if cmds.objExists(self.maze_group):
            cmds.delete(self.maze_group)
        cmds.group(em=True, n=self.maze_group)

        self.wall_height = wall_h
        random.seed(seed if seed else None)


        self.maze = [[0 for _ in range(cols)] for _ in range(rows)]
        self.start = (0, 0)
        self._carve(0, 0)


        walkable_cells = [(r, c) for r in range(rows) for c in range(cols)
                          if self.maze[r][c] == 1 and (r, c) != self.start]
        self.end = random.choice(walkable_cells)


        for r in range(rows):
            for c in range(cols):
                if self.maze[r][c] == 0:
                    x = c * self.cell_size
                    z = r * self.cell_size
                    cube = cmds.polyCube(w=self.cell_size, h=wall_h, d=self.cell_size)[0]
                    cmds.move(x, wall_h / 2, z)
                    cmds.parent(cube, self.maze_group)

        self._create_player()
        self._create_goal()
        self._rotate_player("down")

    def _create_goal(self):
        if self.goal and cmds.objExists(self.goal):
            cmds.delete(self.goal)
        self.goal = cmds.polySphere(r=0.4, n="Maze_Goal")[0]
        x = self.end[1] * self.cell_size
        z = self.end[0] * self.cell_size
        cmds.move(x, 0.4, z, self.goal)
        cmds.setAttr(f"{self.goal}.overrideEnabled", 1)
        cmds.setAttr(f"{self.goal}.overrideColor", 17) # สีเหลือง

    def _carve(self, r, c):
        self.maze[r][c] = 1
        dirs = [(0,1),(1,0),(-1,0),(0,-1)]
        random.shuffle(dirs)
        for dr, dc in dirs:
            nr, nc = r + dr*2, c + dc*2
            if 0 <= nr < len(self.maze) and 0 <= nc < len(self.maze[0]) and self.maze[nr][nc] == 0:
                self.maze[r + dr][c + dc] = 1
                self._carve(nr, nc)

    def _create_player(self):
        if self.player and cmds.objExists(self.player):
            cmds.delete(self.player)
        self.player = cmds.polySphere(r=0.5, n="Maze_Player")[0]
        self._move_player_to(self.start)

    def _move_player_to(self, pos):
        x = pos[1] * self.cell_size
        z = pos[0] * self.cell_size
        cmds.move(x, 0.5, z, self.player)

    def _rotate_player(self, direction):

        if not self.player or not cmds.objExists(self.player):
            return
        
        y_rotation = 0
        if direction == "up":       
            y_rotation = 180
        elif direction == "down":   
            y_rotation = 0
        elif direction == "left":   
            y_rotation = -90
        elif direction == "right":  
            y_rotation = 90
        

        cmds.rotate(0, y_rotation, 0, self.player, absolute=True, objectSpace=True)

    def get_player_grid(self):
        pos = cmds.xform(self.player, q=True, t=True, ws=True)
        r = int(round(pos[2] / self.cell_size))
        c = int(round(pos[0] / self.cell_size))
        return (r, c)

    def move_player(self, direction):
        r, c = self.get_player_grid()
        

        nr, nc = r, c 
        if direction == "up": nr -= 1
        elif direction == "down": nr += 1
        elif direction == "left": nc -= 1
        elif direction == "right": nc += 1

        if self.on_player_moved:
            self.on_player_moved()
        

        if 0 <= nr < len(self.maze) and 0 <= nc < len(self.maze[0]) and self.maze[nr][nc] == 1:
            

            self._rotate_player(direction)
            
            self._move_player_to((nr, nc))
            
            if (nr, nc) == self.end:
                cmds.inViewMessage(amg="<hl>You Win!</hl>", pos='midCenter', fade=True)
                return "You Win!"
            return "Moved!"
        return "Blocked!"

    def set_camera(self, mode="Third Person"):
        if self.camera and cmds.objExists(self.camera):
            cmds.delete(self.camera)

        self.camera = cmds.camera(name="Maze_Cam")[0]
        
        if not self.player or not cmds.objExists(self.player):
             cmds.warning("Player object not found. Cannot set camera.")
             return

        if mode == "Third Person":

            cmds.parent(self.camera, self.player)
            


            cmds.move(0, 3, -8, self.camera, r=True, objectSpace=True)
            

            cmds.rotate(15, 0, 0, self.camera, r=True, objectSpace=True)

        elif mode == "First Person":

            cmds.parent(self.camera, self.player)


            cmds.move(0, 1.5, 0.2, self.camera, r=True, objectSpace=True) 
            
        try:
            cmds.lookThru(self.camera)
        except Exception as e:
            cmds.warning(f"Cannot switch viewport: {e}")

    def reset_scene(self):
        for obj in [self.maze_group, self.player, self.goal]:
            if obj and cmds.objExists(obj):
                cmds.delete(obj)
        self.maze = []


class MazeUI(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Maze Adventure")
        self.setMinimumWidth(280)
        

        self.setFocusPolicy(QtCore.Qt.StrongFocus) 
        
        self.core = MazeCore()
        self.build_ui()
        self.apply_style()

    def build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)


        grid = QtWidgets.QGridLayout()
        grid.addWidget(QtWidgets.QLabel("Rows:"), 0, 0)
        self.rows = QtWidgets.QSpinBox(); self.rows.setValue(10)
        grid.addWidget(self.rows, 0, 1)
        grid.addWidget(QtWidgets.QLabel("Cols:"), 1, 0)
        self.cols = QtWidgets.QSpinBox(); self.cols.setValue(10)
        grid.addWidget(self.cols, 1, 1)
        grid.addWidget(QtWidgets.QLabel("Wall Height:"), 2, 0)
        self.wall_h = QtWidgets.QDoubleSpinBox(); self.wall_h.setValue(3.0)
        grid.addWidget(self.wall_h, 2, 1)
        layout.addLayout(grid)


        btns = QtWidgets.QHBoxLayout()
        self.btn_gen = QtWidgets.QPushButton("Generate Maze")
        self.btn_reset = QtWidgets.QPushButton("Reset")
        btns.addWidget(self.btn_gen)
        btns.addWidget(self.btn_reset)
        layout.addLayout(btns)


        layout.addWidget(QtWidgets.QLabel("Move Player (Use Arrow Keys):")) # ⭐️ อัปเดตข้อความ
        ctl = QtWidgets.QGridLayout()
        self.btn_up = QtWidgets.QPushButton("↑")
        self.btn_down = QtWidgets.QPushButton("↓")
        self.btn_left = QtWidgets.QPushButton("←")
        self.btn_right = QtWidgets.QPushButton("→")
        ctl.addWidget(self.btn_up, 0, 1)
        ctl.addWidget(self.btn_left, 1, 0)
        ctl.addWidget(self.btn_down, 1, 1)
        ctl.addWidget(self.btn_right, 1, 2)
        layout.addLayout(ctl)

        layout.addWidget(QtWidgets.QLabel("Camera Mode:"))
        self.cam_mode = QtWidgets.QComboBox()

        self.cam_mode.addItems(["Third Person", "First Person"])
        layout.addWidget(self.cam_mode)
        self.btn_cam = QtWidgets.QPushButton("Apply Camera")
        layout.addWidget(self.btn_cam)

        self.btn_gen.clicked.connect(self.on_generate)
        self.btn_reset.clicked.connect(self.core.reset_scene)
        self.btn_cam.clicked.connect(lambda: self.core.set_camera(self.cam_mode.currentText()))
        self.btn_up.clicked.connect(lambda: self.core.move_player("up"))
        self.btn_down.clicked.connect(lambda: self.core.move_player("down"))
        self.btn_left.clicked.connect(lambda: self.core.move_player("left"))
        self.btn_right.clicked.connect(lambda: self.core.move_player("right"))
        self.btn_persp = QtWidgets.QPushButton("Back to Perspective")
        layout.addWidget(self.btn_persp)
        self.btn_persp.clicked.connect(lambda: cmds.lookThru('persp'))

        self.status = QtWidgets.QLabel("Ready")
        layout.addWidget(self.status)

        self.minimap = MazeMiniMap(self.core)
        self.core.on_player_moved = self.minimap.update
        layout.addWidget(QtWidgets.QLabel("Mini Map:"))
        layout.addWidget(self.minimap)


    def keyPressEvent(self, event: QtGui.QKeyEvent):

        key = event.key()
        
        if key == QtCore.Qt.Key_Up:
            self.core.move_player("up")
        elif key == QtCore.Qt.Key_Down:
            self.core.move_player("down")
        elif key == QtCore.Qt.Key_Left:
            self.core.move_player("left")
        elif key == QtCore.Qt.Key_Right:
            self.core.move_player("right")
        else:

            super().keyPressEvent(event)

    def on_generate(self):
        self.core.generate_maze(
            self.rows.value(),
            self.cols.value(),
            self.wall_h.value()
        )
        self.minimap.update()

        self.core.set_camera(self.cam_mode.currentText())

    def apply_style(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #2a2a2a;
                color: #eee;
            }
            QLabel {
                color: #ccc;
                font-weight: bold;
                /* font-family: Papyrus; */ /* หมายเหตุ: อาจไม่มีฟอนต์นี้ในทุกเครื่อง */
                font-weight: bold;

            }
            QSpinBox, QDoubleSpinBox, QComboBox {
                background-color: #3a3a3a;
                color: #fff;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 2px 4px;
            }
            QPushButton {
                background-color: #444;
                color: #fff;
                border-radius: 6px;
                padding: 6px;
            }
            QPushButton:hover {
                background-color: #00aaff;
            }
            QPushButton:pressed {
                background-color: #0088cc;
            }
        """)


def show_ui():
    global maze_win
    try:
        maze_win.close()
    except:
        pass
    maze_win = MazeUI(get_maya_window())
    maze_win.show()