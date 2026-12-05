from Agents.defender import Defender
from Types.message import Message
from Types.claim import Claim
from Types.packet import Packet
from Types.position import Position
from math import sqrt, hypot
from loader import data



class Defender_Metric(Defender):
	def __init__(self, id, position):
		self.enemy_positions = []
		super().__init__(id, position)

	def broadcast_messages(self, message_grid):
		messages = []
		claims = {}
		
		# check if enemy locations are known
		for threat in self.known_threats:
			
			if (self.id not in threat.sendhist or len(threat.sendhist) == 1) and threat.lifetime < data["K"]:
				# print("shouldn't be here")
				# assemble broadcast
				messages.append(
					Message(
						threat.id,
						threat.sendhist + [self.id],
						Position(threat.pos.x, threat.pos.y),
						threat.lifetime + 1
					)
		)

		# if self.id == 0: print(self.target_claims)
		for attacker_id, claim in self.target_claims.items():
			if (self.id not in claim.sendhist or len(claim.sendhist) == 1) and claim.lifetime < data["K"]:
				# print("or here")
				claims.setdefault(
					attacker_id,
					Claim(
						attacker_id,
						claim.defender_id,
						claim.sendhist + [self.id],
						claim.lifetime + 1
					)
				)

		
		#place message in arena within radius
		broadcast_points = self.__get_circle()
		for point in broadcast_points:
			message_grid.grid[point[0]][point[1]].append(Packet(self.id, self.pos, messages, claims))

	def read_messages(self, message_grid):
		cells = self.__get_nearby_cells()
		
		read_ids = []
		
		for cell in cells:
			packets = message_grid.grid[cell[0]][cell[1]]
			
			for packet in packets:
				
				if packet.sender_id in read_ids:
					continue

				read_ids.append(packet.sender_id)
				sender_position = packet.sender_pos
				euclidean = sqrt((sender_position.x-self.pos.x)**2 + (sender_position.y-self.pos.y)**2)
				if euclidean <= data["comm_radius"]:
					self.known_threats, self.target_claims = packet.unpack(self.id, self.known_threats, self.target_claims)

					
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