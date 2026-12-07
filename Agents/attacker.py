from Agents.agent import Agent
from Types.position import Position
from math import sqrt


class Attacker(Agent):
	def __init__(self, config, id, position):
		super().__init__(config, id, position)

	def __str__(self):
			return f"Agent {self.id}: Atk | Pos: ({self.pos.x:.2f}, {self.pos.y:.2f})"

	def __repr__(self):
		return str(self)

	def declareAction(self, step, deff, world):
		if self.config["one_for_all"]:
			if self.id > 0 and step < self.config["ofa_time"]:
				self.declared = Position(0,0)
				return
		defender = self.nearest(deff, world, positions=False)[0].pos
		max_step = self.config["atk_speed"]/self.config["fps"]

		# Direction toward flag
		fx = world.flag.x - self.pos.x
		fy = world.flag.y - self.pos.y

		# Direction away from defender
		dx = self.pos.x - defender.x
		dy = self.pos.y - defender.y

		# Normalize both directions
		flag_dist = sqrt(fx**2 + fy**2)
		def_dist = sqrt(dx**2 + dy**2)

		if flag_dist == 0:
			return

		fx /= flag_dist
		fy /= flag_dist

		if def_dist > 0:
			dx /= def_dist
			dy /= def_dist

		# Combine directions
		avoid_weight = 0.3

		mx = fx + avoid_weight * dx
		my = fy + avoid_weight * dy

		# Normalize final movement
		mag = sqrt(mx**2 + my**2)

		if mag > 0:
			mx = mx / mag * max_step
			my = my / mag * max_step

		self.declared = Position(mx, my)