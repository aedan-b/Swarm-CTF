from Agents.defender import Defender
from Types.claim import Claim
from Types.message import Message
from Types.position import Position
from math import sqrt, hypot
from loader import data

class Defender_Topo(Defender):
	def __init__(self, id, position):
		self.inbox = []
		self.incoming_inbox = []
		super().__init__(id, position)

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
						Message(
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
							Claim(
									attacker_id,
									claim.defender_id,
									claim.sendhist + [self.id],
									claim.lifetime + 1
							)
						)