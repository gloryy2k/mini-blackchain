import logging
import threading
import requests
from typing import List, Optional
from core.blockchain import Blockchain
from core.block import Block
from core.transaction import Transaction
from core.wallet import Wallet
from consensus.voting import VotingManager

logger = logging.getLogger(__name__)


class Node:
    def __init__(self, node_id: str, port: int, peers: List[dict]):
        self.node_id = node_id
        self.port = port
        self.peers = peers
        self.wallet = Wallet()
        self.blockchain = Blockchain()
        self.voting_manager = VotingManager(total_nodes=len(peers) + 1)
        self.is_leader = False
        self.leader_index = 0
        self.all_nodes = [{"node_id": node_id, "port": port}] + peers

    @property
    def current_leader(self) -> dict:
        return self.all_nodes[self.leader_index % len(self.all_nodes)]

    def rotate_leader(self):
        self.leader_index = (self.leader_index + 1) % len(self.all_nodes)
        self.is_leader = self.current_leader["node_id"] == self.node_id
        logger.info(f"Leader rotated to {self.current_leader['node_id']}")

    def add_transaction(self, tx_data: dict) -> bool:
        tx = Transaction.from_dict(tx_data)
        if self.blockchain.add_transaction(tx):
            logger.info(f"Transaction {tx.tx_id[:8]}... added")
            return True
        return False

    def create_transaction(self, receiver: str, amount: float) -> Optional[dict]:
        tx = Transaction(
            sender=self.wallet.address,
            receiver=receiver,
            amount=amount,
        )
        tx.sign(self.wallet)
        if self.blockchain.add_transaction(tx):
            self._broadcast_transaction(tx)
            return tx.to_dict()
        return None

    def propose_block(self) -> Optional[dict]:
        if not self.is_leader:
            logger.warning(f"Node {self.node_id} is not the leader")
            return None
        block = self.blockchain.create_block(proposer=self.node_id)
        if not block:
            logger.info("No pending transactions to create block")
            return None
        self.voting_manager.start_round(block)
        self.voting_manager.vote(self.node_id, approve=True)
        self._broadcast_block_proposal(block)
        logger.info(f"Block {block.index} proposed with {len(block.transactions)} tx")
        return block.to_dict()

    def receive_block_proposal(self, block_data: dict) -> dict:
        block = Block.from_dict(block_data)
        is_valid = self._validate_proposed_block(block)
        self.voting_manager.start_round(block)
        self.voting_manager.vote(self.node_id, approve=is_valid)
        self._broadcast_vote(block.hash, is_valid)
        return {
            "node_id": self.node_id,
            "block_index": block.index,
            "vote": "approve" if is_valid else "reject",
        }

    def receive_vote(self, block_hash: str, voter_id: str, approve: bool) -> Optional[dict]:
        result = self.voting_manager.vote(voter_id, approve)
        if result and result["status"] == "approved":
            round_obj = self.voting_manager.history[-1]
            block = round_obj.block
            if self.blockchain.add_block(block):
                logger.info(f"Block {block.index} finalized and added to chain")
                self.rotate_leader()
                self._broadcast_finalized_block(block)
                return block.to_dict()
        return result

    def receive_finalized_block(self, block_data: dict) -> bool:
        block = Block.from_dict(block_data)
        if self.blockchain.add_block(block):
            self.rotate_leader()
            logger.info(f"Finalized block {block.index} added to chain")
            return True
        logger.warning(f"Failed to add finalized block {block.index}")
        return False

    def _validate_proposed_block(self, block: Block) -> bool:
        if block.previous_hash != self.blockchain.last_block.hash:
            return False
        if block.index != len(self.blockchain.chain):
            return False
        for tx in block.transactions:
            if tx.sender != "SYSTEM" and not tx.verify():
                return False
        return True

    def _send_to_peer(self, peer, path, data):
        try:
            requests.post(
                f"http://localhost:{peer['port']}{path}",
                json=data,
                timeout=3,
            )
        except requests.exceptions.RequestException:
            logger.warning(f"Failed to send to {peer['node_id']}")

    def _broadcast(self, path, data):
        for peer in self.peers:
            t = threading.Thread(target=self._send_to_peer, args=(peer, path, data), daemon=True)
            t.start()

    def _broadcast_transaction(self, tx: Transaction):
        self._broadcast("/api/transaction/receive", tx.to_dict())

    def _broadcast_block_proposal(self, block: Block):
        self._broadcast("/api/block/propose", block.to_dict())

    def _broadcast_vote(self, block_hash: str, approve: bool):
        self._broadcast("/api/block/vote", {
            "block_hash": block_hash,
            "voter_id": self.node_id,
            "approve": approve,
        })

    def _broadcast_finalized_block(self, block: Block):
        self._broadcast("/api/block/finalized", block.to_dict())

    def get_status(self) -> dict:
        return {
            "node_id": self.node_id,
            "port": self.port,
            "address": self.wallet.address,
            "is_leader": self.is_leader,
            "current_leader": self.current_leader["node_id"],
            "chain_length": len(self.blockchain.chain),
            "pending_tx": len(self.blockchain.pending_transactions),
            "peers": [p["node_id"] for p in self.peers],
            "chain_valid": self.blockchain.validate_chain(),
        }
