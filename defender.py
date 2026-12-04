from agent import Agent
from position import Position
from math import sqrt, hypot
import copy

import json
import argparse
from pathlib import Path
parser = argparse.ArgumentParser()
parser.add_argument("--config", default="setup.json", help="Path to simulation configuration")
args = parser.parse_args()
config_path = Path(__file__).parent / args.config
with open(config_path, "r") as f:
    data = json.load(f)

class Defender(Agent):
	def __init__(self, id, position):
		self.messages = []
		self.known_threats = []
		super().__init__(id, position)

	def __str__(self):
		return (
				f"Def Agent {self.id:<3}|  "
				f"Pos: ({self.pos.x:>6.2f}, {self.pos.y:>6.2f})  |  "
				f"Declared: ({self.declared.x:>6.2f}, {self.declared.y:>6.2f})"
		  )

	def __repr__(self):
		return str(self)

	#returns a movement vector pointed directly at the threat
	#not currently in use
	def declareChase(self, target, world, max_step = data["def_speed"]/data["fps"]):
		x,y = target.x-self.pos.x, target.y-self.pos.y
		x_scaled = x / (sqrt(x**2 + y**2)) * max_step
		y_scaled = y / (sqrt(x**2 + y**2)) * max_step
		return Position(x_scaled,y_scaled)

	#attepts to find a point were the defender could intercept the attacker (assuming the attacker moves straight at the flag)
	#capped at time horizon
	#returns a movement vector toward intercept point or time horizon point
	def declareIntercept(self, target, world,	max_step=data["def_speed"] / data["fps"]):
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
		dxx = dx / capture_dist*data["atk_speed"]
		dyy = dy / capture_dist*data["atk_speed"]

		horizon = min(
			5,
			int(capture_dist / data["atk_speed"])
		)
		for i in range(1, 10*horizon + 1):
			t = i / 10

			# Predicted attacker position
			px = ax + dxx * t
			py = ay + dyy * t

			# Defender distance to predicted position
			dist = hypot(px - cx, py - cy)

			# Can defender reach this position by time t?
			if dist <= data["def_speed"] * t:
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

		step = min(max_step, distance)

		move_x = move_x / distance * step
		move_y = move_y / distance * step

		return Position(move_x, move_y)

class Defender_Topo(Defender):
	def __init__(self, id, position):
		self.inbox = []
		self.incoming_inbox = []
		self.target_claims = {}
		super().__init__(id, position)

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

	# similar to message but handles defenders claiming attackers
	class Claim:
		def __init__(self, attacker_id, defender_id, sendhist, lifetime=0):
			self.attacker_id = attacker_id
			self.defender_id = defender_id
			self.sendhist = sendhist
			self.lifetime = lifetime

	# look for attackers in vision range
	def sense(self, attackers, world):
		for atk in attackers:
			if world.can_see(self.pos, atk.pos):
				self.known_threats.append(self.Message(atk.id, [self.id], atk.pos))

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
		vx = dx / center_dist * data["atk_speed"]
		vy = dy / center_dist * data["atk_speed"]

		# Defender position
		cx, cy = self.pos.x, self.pos.y

		# Time until attacker reaches flag
		atk_time = capture_dist / data["atk_speed"]

		# Check possible interception times
		for i in range(1, int(atk_time * 10) + 1):
			t = i / 10

			# Predicted attacker position
			px = ax + vx * t
			py = ay + vy * t

			# Defender distance to predicted position
			dist = hypot(px - cx, py - cy)

			# Can defender reach this position?
			if dist <= .9 * data["def_speed"] * t:
					return True

		return False

	# Weighted target priority
	# Targets near the flag and near the defender have a higher priority
	def target_priority(self, threat, world):
		defender_dist = sqrt(world.distance2(self.pos, threat.pos))
		flag_dist = world.distance_to_flag(threat.pos)
		L = data["size"]
		w_d = 0.4
		w_f = 0.6
		return (
			w_d * defender_dist / L +
			w_f * flag_dist / L
		)

	def declareAction(self, deff, world):
		max_step = data["def_speed"]/data["fps"]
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
						self.target_claims[threat.id] = self.Claim(
							threat.id,
							self.id,
							[self.id],
							0
						)
						break
			if target is None: #or if none unclaimed grab highest priority
				target = threats[0]
			#Manuver
			self.declared = self.declareIntercept(target.pos, world)

	def read(self):
		if self.inbox:
			self.known_threats.extend(self.inbox)
			self.inbox = []

	def pull(self, deff, world): #broadcast equivalent, also pulls claims
		existing_ids = {t.id for t in self.incoming_inbox}
		for neighbor in self.nearest(deff, world, data["Topo_n"]+1, False): #pull from closest neighbors
			if neighbor.id == self.id:
				continue
			for threat in neighbor.known_threats:
				if (threat.id not in existing_ids
					and threat.lifetime < data["K"]
					and self.id not in threat.sendhist): #agent is not in send history and lifetime less then max
					self.incoming_inbox.append(
						self.Message(
							threat.id,
							threat.sendhist + [self.id],
							Position(threat.pos.x, threat.pos.y),
							threat.lifetime + 1
						)
					)
					existing_ids.add(threat.id)
			# Pull target claims
			for attacker_id, claim in neighbor.target_claims.items():
					if claim.lifetime < data["K"] and self.id not in claim.sendhist:
						self.target_claims.setdefault(
							attacker_id,
							self.Claim(
									attacker_id,
									claim.defender_id,
									claim.sendhist + [self.id],
									claim.lifetime + 1
							)
						)

	def clear(self):
		self.known_threats = []
		self.target_claims = {}
			

class Defender_Metric(Defender):
	def __init__(self, id, position):
		self.enemy_positions = []
		super().__init__(id, position)

	def sense(self, attackers, world):
		for atk in attackers:
			if world.can_see(self.pos, atk.pos):
				self.enemy_positions.append(atk.pos)
				self.known_threats.append(atk.pos)

	def declareAction(self, deff, world):
		max_step = data["def_speed"]/data["fps"]
		#random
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
			#Target
			target = self.nearest(self.known_threats, world)[0]
			#Manuver
			self.declareIntercept(target, world)

	def broadcast_messages(self, message_grid):
		
		# check if enemy locations are known
		if self.enemy_positions:
			
			# assemble broadcast
			self.messages.append(
				{
					"agent_ids" : [],
					"position" : self.pos,
					"action" : self.declared,
					"enemy_positions" : self.enemy_positions
				}
			)

		# for all received messages, forward them
		for message in self.messages:
			
			# if this agent has already sent this message or if the message has been sent K times skip it
			if self.id in message["agent_ids"] or len(message["agent_ids"]) >= data["K"]:
				continue
			
			message["agent_ids"].append(self.id)
			message["position"] = self.pos

			#place message in arena within radius
			broadcast_points = self.__get_circle()
			for point in broadcast_points:
				message_grid.grid[point[0]][point[1]].append(message)

	def read_messages(self, message_grid):
		cells = self.__get_nearby_cells()
		
		read_ids = []
		messages = []
		
		for cell in cells:
			messages = message_grid.grid[cell[0]][cell[1]]
			
			for message in messages:
				
				if message["agent_ids"] in read_ids or self.id in message["agent_ids"]:
					continue
				read_ids.append(message["agent_ids"])
				sender_position = message["position"]
				euclidean = sqrt((sender_position.x-self.pos.x)**2 + (sender_position.y-self.pos.y)**2)
				if euclidean <= data["comm_radius"]:
					self.messages.append(copy.deepcopy(message))
					# self.enemy_positions.extend(message["enemy_positions"])
					self.known_threats.extend(message["enemy_positions"])

	def __get_nearby_cells(self):
		int_x = int(self.pos.x)
		int_y = int(self.pos.y)
		neighbor_cells = []

		for x in range(int_x-1, int_x+2):
			for y in range(int_y-1, int_y+2):
				self.__safe_append(neighbor_cells, [x, y])

		return neighbor_cells

	def __check_boundaries(self, point, grid_size=data["size"]):
		if point[0] < 0 or point[1] < 0:
			return False
		if point[0] >= grid_size or point[1] >= grid_size:
			return False
		else:
			return True

	def __get_circle(self):
		# returns a list of points in a circle around the agent with a given radius
		circle_positions=[]
		
		circle_x = data["comm_radius"]
		circle_y = 0
		while circle_x >= circle_y:
			for i in range(circle_x + 1):

				self.__safe_append(circle_positions, [circle_x + int(self.pos.x) - i, circle_y + int(self.pos.y)]) 	# first octant ++  |  (x-i),  y 
				self.__safe_append(circle_positions, [circle_y + int(self.pos.x), circle_x + int(self.pos.y) - i]) 	# second octant    |  y,      (x-i)
				self.__safe_append(circle_positions, [-circle_y + int(self.pos.x), circle_x + int(self.pos.y) - i]) 	# third octant -+  | -y,      (x-i)
				self.__safe_append(circle_positions, [-circle_x + int(self.pos.x) + i, circle_y + int(self.pos.y)]) 	# fourth octant    | -(x-i),  y
				self.__safe_append(circle_positions, [-circle_x + int(self.pos.x) + i, -circle_y + int(self.pos.y)]) 	# fifth octant +-  | -(x-i), -y
				self.__safe_append(circle_positions, [-circle_y + int(self.pos.x), -circle_x + int(self.pos.y) + i]) 	# sixth octant     | -y,     -(x-i)
				self.__safe_append(circle_positions, [circle_y + int(self.pos.x), -circle_x + int(self.pos.y) + i]) 	# seventh octant --|  y,     -(x-i) 
				self.__safe_append(circle_positions, [circle_x + int(self.pos.x) - i, -circle_y + int(self.pos.y)]) 	# eighth octant    |  (x-i), -y
			

			d = sqrt((circle_x - 0.5)**2 + (circle_y + 1)**2)
			if d > data["comm_radius"]:
				circle_x -= 1

			circle_y += 1

		return circle_positions

	def __safe_append(self, array, point):
		if self.__check_boundaries(point):
			array.append(point)
	