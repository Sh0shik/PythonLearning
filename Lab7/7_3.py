class square():
    def __init__(self, side):
        self.side = side
    @staticmethod
    def ploshad(side):
        print(side * side)
square.ploshad(5)
