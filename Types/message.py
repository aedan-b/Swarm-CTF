class Message():
    def __init__(self, id, sendhist, enemy_pos, lifetime = 0):
        self.id = id
        self.sendhist = sendhist
        self.pos = enemy_pos
        self.lifetime = lifetime
    def __str__(self):
        return (
                f"Agents {', '.join(map(str, self.sendhist))}|  "
                f"Pos: ({self.pos.x:>6.2f}, {self.pos.y:>6.2f})  |  "
                f"Lifetime: {self.lifetime:>6.2f}"
            )
    def __repr__(self):
        return str(self)