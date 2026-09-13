import logging
from enum import Enum
from typing import Dict, Optional
from core.block import Block

logger = logging.getLogger(__name__)


class VoteType(Enum):
    APPROVE = "approve"
    REJECT = "reject"


class VotingRound:
    def __init__(self, block: Block, total_nodes: int):
        self.block = block
        self.total_nodes = total_nodes
        self.votes: Dict[str, VoteType] = {}
        self.status = "voting"

    @property
    def required_approvals(self) -> int:
        return (2 * self.total_nodes) // 3 + (1 if (2 * self.total_nodes) % 3 else 0)

    @property
    def approve_count(self) -> int:
        return sum(1 for v in self.votes.values() if v == VoteType.APPROVE)

    @property
    def reject_count(self) -> int:
        return sum(1 for v in self.votes.values() if v == VoteType.REJECT)

    def cast_vote(self, node_id: str, vote: VoteType) -> bool:
        if node_id in self.votes:
            logger.warning(f"Node {node_id} already voted")
            return False
        self.votes[node_id] = vote
        self.block.add_vote(node_id, vote == VoteType.APPROVE)
        logger.info(
            f"Node {node_id} voted {vote.value} "
            f"({self.approve_count}/{self.required_approvals} needed)"
        )
        self._check_result()
        return True

    def _check_result(self):
        if self.approve_count >= self.required_approvals:
            self.status = "approved"
            self.block.finalize()
            logger.info(f"Block {self.block.index} APPROVED by consensus")
        elif self.reject_count > self.total_nodes - self.required_approvals:
            self.status = "rejected"
            logger.info(f"Block {self.block.index} REJECTED by consensus")

    def to_dict(self) -> dict:
        return {
            "block_index": self.block.index,
            "block_hash": self.block.hash,
            "total_nodes": self.total_nodes,
            "required_approvals": self.required_approvals,
            "votes": {k: v.value for k, v in self.votes.items()},
            "approve_count": self.approve_count,
            "reject_count": self.reject_count,
            "status": self.status,
        }


class VotingManager:
    def __init__(self, total_nodes: int):
        self.total_nodes = total_nodes
        self.current_round: Optional[VotingRound] = None
        self.history: list = []

    def start_round(self, block: Block) -> VotingRound:
        if self.current_round and self.current_round.status == "voting":
            self.history.append(self.current_round)
        self.current_round = VotingRound(block, self.total_nodes)
        logger.info(f"Voting round started for block {block.index}")
        return self.current_round

    def vote(self, node_id: str, approve: bool) -> Optional[dict]:
        if not self.current_round:
            return None
        vote_type = VoteType.APPROVE if approve else VoteType.REJECT
        self.current_round.cast_vote(node_id, vote_type)
        result = self.current_round.to_dict()
        if self.current_round.status != "voting":
            self.history.append(self.current_round)
            self.current_round = None
        return result

    def to_dict(self) -> dict:
        return {
            "current_round": self.current_round.to_dict() if self.current_round else None,
            "history": [r.to_dict() for r in self.history],
            "total_nodes": self.total_nodes,
        }
