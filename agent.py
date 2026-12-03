# classes for:
  # attackers
  # defenders
  # how they interact
  # how they move
  # each agent's goal
	 # defend flag
	 # "touch" flag
from position import Position
from heapq import nsmallest

class Agent():
	def __init__(self, id, position):
		self.id = id
		self.pos = position
		self.declared = Position(0.0, 0.0)

	def nearest(self, list, world, n = 1, positions = True):
		if positions:
			return nsmallest(n, list, key=lambda p: world.distance2(self.pos, p))
		else:
			return nsmallest(n, list, key=lambda p: world.distance2(self.pos, p.pos))

	def move(self, world):
		new_pos = Position(self.pos.x + self.declared.x,
								 self.pos.y + self.declared.y)
		if(self.pos.x == -9999 and self.pos.y == -9999): #graveyard
			self.declared = Position(0.0,0.0)
		elif(world.validPos(new_pos)):
			self.pos = new_pos
			self.declared = Position(0.0,0.0)
		else:
			print(self.id)
			print(self.pos)
			print(self.declared)
			print("AGENT OUT OF BOUNDS")
			self.declared = Position(0.0,0.0)