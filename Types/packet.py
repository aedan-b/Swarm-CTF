from Types.message import Message



class Packet():
    def __init__(self, sender_id, pos, messages = [], claims = {}):
        self.sender_id = sender_id
        self.sender_pos = pos
        self.messages = messages
        self.claims = claims


    def unpack(self, recipient_id: int, mess_inbox: list[Message], claim_inbox: dict):
        # new_messages = []
        # new_claims = []
        known_threat_ids = [message.id for message in mess_inbox]
        
        for mess in self.messages:
            if recipient_id in mess.sendhist or mess.id in known_threat_ids:
                continue

            mess_inbox.append(mess)

        for attacker_id, claim in self.claims.items():
            if recipient_id in claim.sendhist:
                continue

            claim_inbox.setdefault(
                attacker_id, claim
            )

        return  mess_inbox, claim_inbox