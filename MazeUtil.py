import maya.cmds as cmds
import random

class MazeCore:
    def __init__(self):
        self.maze = []
        self.player = None
        self.start = (0, 0)
        self.end = None
        self.cell_size = 2
        self.wall_height = 3
        self.maze_group = "Maze_Group"
        self.camera = None

    def generate_maze(self, rows, cols, wall_h, seed=None):
        if cmds.objExists(self.maze_group):
            cmds.delete(self.maze_group)
        cmds.group(em=True, n=self.maze_group)

        self.wall_height = wall_h
        random.seed(seed if seed else None)

        self.maze = [[0 for _ in range(cols)] for _ in range(rows)]
        self.start = (0, 0)
        self.end = (rows - 1, cols - 1)
        self._carve(0, 0)

        for r in range(rows):
            for c in range(cols):
                if self.maze[r][c] == 0:
                    x = c * self.cell_size
                    z = r * self.cell_size
                    cube = cmds.polyCube(w=self.cell_size, h=wall_h, d=self.cell_size)[0]
                    cmds.move(x, wall_h / 2, z)
                    cmds.parent(cube, self.maze_group)

        self._create_goal()
        self._create_player()

    def _create_goal(self):
        if cmds.objExists("Maze_Goal"):
            cmds.delete("Maze_Goal")

        x = self.end[1] * self.cell_size
        z = self.end[0] * self.cell_size

        goal = cmds.polyPlane(w=self.cell_size, h=self.cell_size, sx=1, sy=1, n="Maze_Goal")[0]
        cmds.move(x, 0.02, z) 
        cmds.rotate(-90, 0, 0, goal)

        shader = cmds.shadingNode("lambert", asShader=True, name="goal_shader")
        cmds.setAttr(shader + ".color", 0, 1, 0, type="double3")  # สีเขียว
        sg = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name=shader + "SG")
        cmds.connectAttr(shader + ".outColor", sg + ".surfaceShader", f=True)
        cmds.sets(goal, e=True, forceElement=sg)

        cmds.parent(goal, self.maze_group)

    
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
        self.player = cmds.polyCube(r=0.5, n="Maze_Player")[0]
        self._move_player_to(self.start)

    def _move_player_to(self, pos):
        x = pos[1] * self.cell_size
        z = pos[0] * self.cell_size
        cmds.move(x, 0.5, z, self.player)

    def get_player_grid(self):
        pos = cmds.xform(self.player, q=True, t=True, ws=True)
        r = int(round(pos[2] / self.cell_size))
        c = int(round(pos[0] / self.cell_size))
        return (r, c)

    def move_player(self, direction):
        r, c = self.get_player_grid()
        if direction == "up": r -= 1
        elif direction == "down": r += 1
        elif direction == "left": c -= 1
        elif direction == "right": c += 1

        if 0 <= r < len(self.maze) and 0 <= c < len(self.maze[0]) and self.maze[r][c] == 1:
            self._move_player_to((r, c))
            if (r, c) == self.end:
                return "You Win!"
            return "Moved!"
        return "Blocked!"

    def set_camera(self, mode="Third Person"):
        if self.camera and cmds.objExists(self.camera):
            cmds.delete(self.camera)

        self.camera = cmds.camera(name="Maze_Cam")[0]
        player_pos = cmds.xform(self.player, q=True, t=True, ws=True)

        if mode == "Third Person":
            cmds.move(player_pos[0] - 5, 3, player_pos[2] - 5, self.camera)
            cmds.aimConstraint(self.player, self.camera)
        elif mode == "First Person":
            cmds.parent(self.camera, self.player)
            cmds.move(0, 1.5, 0, self.camera, r=True)

    def reset_scene(self):
        if cmds.objExists(self.maze_group):
            cmds.delete(self.maze_group)
        if self.player and cmds.objExists(self.player):
            cmds.delete(self.player)
        self.maze = []
