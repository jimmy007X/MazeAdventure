from PySide6 import QtWidgets, QtGui

class MazeMiniMap(QtWidgets.QLabel):
    def __init__(self, core, size=200):
        super().__init__()
        self.core = core
        self.size = size
        self.setFixedSize(size, size)
        self.setStyleSheet("background-color: #111; border: 1px solid #555;")
    
    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.core.maze:
            return
        
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        rows = len(self.core.maze)
        cols = len(self.core.maze[0])
        cell_w = self.size / cols
        cell_h = self.size / rows

        for r in range(rows):
            for c in range(cols):
                if self.core.maze[r][c] == 0:  # กำแพง
                    painter.fillRect(c * cell_w, r * cell_h, cell_w, cell_h, QtGui.QColor("#333"))
                else:
                    painter.fillRect(c * cell_w, r * cell_h, cell_w, cell_h, QtGui.QColor("#1a1a1a"))

        # 🔹 Player
        if self.core.player and self.core.maze:
            pr, pc = self.core.get_player_grid()
            painter.setBrush(QtGui.QColor("#00ffff"))
            painter.drawEllipse(pc * cell_w + cell_w/4, pr * cell_h + cell_h/4, cell_w/2, cell_h/2)

        # 🔸 Goal
        if self.core.end:
            gr, gc = self.core.end
            painter.setBrush(QtGui.QColor("#ffcc00"))
            painter.drawEllipse(gc * cell_w + cell_w/4, gr * cell_h + cell_h/4, cell_w/2, cell_h/2)

        painter.end()
