import hashlib
import json
import time
from typing import List
from .transaction import Transaction


class Block:
    def __init__(self, index: int, transactions: List[Transaction],
                 previous_hash: str, proposer: str):
        self.index = index
        self.timestamp = time.time()
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.proposer = proposer
        self.votes = {}
        self.finalized = False
        self.hash = self.calculate_hash()

    def calculate_hash(self) -> str:
        block_data = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": [tx.to_dict() for tx in self.transactions],
            "previous_hash": self.previous_hash,
            "proposer": self.proposer,
        }, sort_keys=True)
        return hashlib.sha256(block_data.encode()).hexdigest()

    def add_vote(self, node_id: str, approve: bool):
        self.votes[node_id] = approve

    def check_consensus(self, total_nodes: int) -> bool:
        if not self.votes:
            return False
        approve_count = sum(1 for v in self.votes.values() if v)
        required = (2 * total_nodes) // 3 + (1 if (2 * total_nodes) % 3 else 0)
        return approve_count >= required

    def finalize(self):
        self.finalized = True

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": [tx.to_dict() for tx in self.transactions],
            "previous_hash": self.previous_hash,
            "proposer": self.proposer,
            "votes": self.votes,
            "finalized": self.finalized,
            "hash": self.hash,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Block":
        transactions = [Transaction.from_dict(tx) for tx in data["transactions"]]
        block = cls(
            index=data["index"],
            transactions=transactions,
            previous_hash=data["previous_hash"],
            proposer=data["proposer"],
        )
        block.timestamp = data["timestamp"]
        block.votes = data.get("votes", {})
        block.finalized = data.get("finalized", False)
        block.hash = data["hash"]
        return block
