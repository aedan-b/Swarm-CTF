# similar to message but handles defenders claiming attackers
class Claim:
    def __init__(self, attacker_id, defender_id, sendhist, lifetime=0):
        self.attacker_id = attacker_id
        self.defender_id = defender_id
        self.sendhist = sendhist
        self.lifetime = lifetime