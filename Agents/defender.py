from Agents.agent import Agent
from Types.position import Position
from Types.message import Message
from Types.claim import Claim
from math import sqrt, hypot

class Defender(Agent):
	def __init__(self, config, id, position):
		self.messages = []
		self.known_threats = []
		self.target_claims = {}
		self.inbox = []
		self.incoming_inbox = []
		self.declared = Position(0,0)
		super().__init__(config, id, position)

	def __str__(self):
		return (
				f"Def Agent {self.id:<3}|  "
				f"Pos: ({self.pos.x:>6.2f}, {self.pos.y:>6.2f})  |  "
				f"Declared: ({self.declared.x:>6.2f}, {self.declared.y:>6.2f})" # type: ignore
		  )

	def __repr__(self):
		return str(self)

	def pull(self, deff, world):
		print("\033[41mUnimplemented pull was called\033[00m")

	def read(self):
		print("\033[41mUnimplemented read was called\033[00m")

	def broadcast_messages(self, message_grid):
		print("\033[41mUnimplemented broadcast_messages was called\033[00m")

	def read_messages(self, message_grid):
		print("\033[41mUnimplemented read_messages was called\033[00m")

	# look for attackers in vision range
	def sense(self, attackers, world):
		for atk in attackers:
			if world.can_see(self.pos, atk.pos):
				self.known_threats.append(Message(atk.id, [self.id], atk.pos))

	#returns a movement vector pointed directly at the threat
	#not currently in use
	def declareChase(self, target, max_step):
		x,y = target.x-self.pos.x, target.y-self.pos.y
		x_scaled = x / (sqrt(x**2 + y**2)) * max_step
		y_scaled = y / (sqrt(x**2 + y**2)) * max_step
		return Position(x_scaled,y_scaled)

	#attepts to find a point were the defender could intercept the attacker (assuming the attacker moves straight at the flag)
	#capped at time horizon
	#returns a movement vector toward intercept point or time horizon point
	def declareIntercept(self, target, world, max_step):
		ax, ay = target.x, target.y
		fx, fy = world.flag.x, world.flag.y
		dx,dy = fx-ax, fy-ay
		capture_dist = world.distance_to_flag(target)
		intercept = None
		if capture_dist == 0:
			self.declared = Position(0, 0)
			return
		#defender
		cx, cy = self.pos.x, self.pos.y
		dxx = dx / capture_dist*self.config["atk_speed"]
		dyy = dy / capture_dist*self.config["atk_speed"]

		horizon = min(
			5,
			int(capture_dist / self.config["atk_speed"])
		)
		for i in range(1, 10*horizon + 1):
			t = i / 10

			# Predicted attacker position
			px = ax + dxx * t
			py = ay + dyy * t

			# Defender distance to predicted position
			dist = hypot(px - cx, py - cy)

			# Can defender reach this position by time t?
			if dist <= self.config["def_speed"] * t + self.config["agent_radius"]/2:
				intercept = Position(px, py)
				break
		
		if intercept is None:
			intercept = Position(
					ax + dxx * horizon,
					ay + dyy * horizon
			)
		move_x = intercept.x - cx
		move_y = intercept.y - cy
		distance = hypot(move_x, move_y)

		if distance == 0:
			return Position(0, 0)

		step = min(max_step, distance + self.config["agent_radius"]/2)

		move_x = move_x / distance * step
		move_y = move_y / distance * step

		return Position(move_x, move_y)


	# checks if it is possible for the defender to intercept the attacker before they reach the flag
	# safety margin 10%
	def can_intercept(self, target, world):
		ax, ay = target.pos.x, target.pos.y
		fx, fy = world.flag.x, world.flag.y
		dx, dy = fx - ax, fy - ay
		center_dist = hypot(dx, dy)
		capture_dist = world.distance_to_flag(target.pos)
		if capture_dist == 0:
			return False
		# Attacker velocity
		vx = dx / center_dist * self.config["atk_speed"]
		vy = dy / center_dist * self.config["atk_speed"]

		# Defender position
		cx, cy = self.pos.x, self.pos.y

		# Time until attacker reaches flag
		atk_time = capture_dist / self.config["atk_speed"]

		# Check possible interception times
		for i in range(1, int(atk_time * 10) + 1):
			t = i / 10

			# Predicted attacker position
			px = ax + vx * t
			py = ay + vy * t

			# Defender distance to predicted position
			dist = hypot(px - cx, py - cy)

			# Can defender reach this position?
			if dist <= .9 * self.config["def_speed"] * t:
					return True

		return False

	# Weighted target priority
	# Targets near the flag and near the defender have a higher priority
	def target_priority(self, threat, world):
		defender_dist = sqrt(world.distance2(self.pos, threat.pos))
		flag_dist = world.distance_to_flag(threat.pos)
		L = self.config["size"]
		w_d = 0.4
		w_f = 0.6
		return (
			w_d * defender_dist / L +
			w_f * flag_dist / L
		)


	def declareAction(self, deff, world):
		max_step = self.config["def_speed"]/self.config["fps"]
		# no known attackers, nudges defender away from close allies
		if not self.known_threats:
			ally_near = self.nearest(deff, world, 2, positions=False)[1]
			x,y = self.pos.x-ally_near.pos.x, self.pos.y-ally_near.pos.y
			dist2 = world.distance2(self.pos, ally_near.pos)
			if x==0: x_scaled=0
			else: x_scaled = x / (sqrt(x**2 + y**2)) * max_step * min(1, 13/dist2)
			if y==0: y_scaled=0
			else: y_scaled = y / (sqrt(x**2 + y**2)) * max_step * min(1, 13/dist2)
			away = Position(x_scaled, y_scaled )
			self.declared = away
			# self.declared = Position(random.uniform(-max_step, max_step),random.uniform(-max_step, max_step))
		else:
			# Sort attackers by distance. Only reachable attackers are on this list
			threats = sorted(
				[
					t for t in self.known_threats
					if self.can_intercept(t, world)
				],
				key=lambda t: self.target_priority(t, world)
			)
			# Defender only knows about threats they can't reach -> move towards flag
			if not threats:
				x,y = world.flag.x-self.pos.x, world.flag.y-self.pos.y
				dist2 = world.distance2(self.pos, world.flag)
				if x==0: x_scaled=0
				else: x_scaled = x / (sqrt(x**2 + y**2)) * max_step
				if y==0: y_scaled=0
				else: y_scaled = y / (sqrt(x**2 + y**2)) * max_step
				toward_flag = Position(x_scaled, y_scaled )
				self.declared = toward_flag
				return
			target = None
			for threat in threats:
				if threat.id not in self.target_claims: #grab an unclaimed attacker
						target = threat
						self.target_claims[threat.id] = Claim(
							threat.id,
							self.id,
							[self.id],
							0
						)
						break
			if target is None: #or if none unclaimed grab highest priority
				target = threats[0]
			#Manuver
			self.declared = self.declareIntercept(target.pos, world, self.config["def_speed"]/self.config["fps"])

	def clear(self):
		self.known_threats = []
		self.target_claims = {}
	