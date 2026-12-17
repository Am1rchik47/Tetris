from settings import GRID_HEIGHT, GRID_WIDTH


class Board:
    def __init__(self, width=GRID_WIDTH, height=GRID_HEIGHT):
        self.width = width
        self.height = height
        self.grid = [[0 for _ in range(width)] for _ in range(height)]

    def fits(self, piece):
        for x, y in piece.cells():
            if x < 0 or x >= self.width or y >= self.height:
                return False
            if y >= 0 and self.grid[y][x] != 0:
                return False
        return True

    def lock(self, piece):
        for x, y in piece.cells():
            if y >= 0:
                self.grid[y][x] = piece.color

    def clear_lines(self):
        remaining = [row for row in self.grid if not all(cell != 0 for cell in row)]
        cleared = self.height - len(remaining)
        self.grid = [[0 for _ in range(self.width)] for _ in range(cleared)] + remaining
        return cleared
