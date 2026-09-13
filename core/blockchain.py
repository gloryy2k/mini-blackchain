import time
from typing import List, Optional
from .block import Block
from .transaction import Transaction


class Blockchain:
    def __init__(self):
        self.chain: List[Block] = []
        self.pending_transactions: List[Transaction] = []
        self._create_genesis_block()

    def _create_genesis_block(self):
        genesis_tx = Transaction(
            sender="SYSTEM",
            receiver="GENESIS",
            amount=0,
        )
        genesis_tx.timestamp = 0
        genesis = Block(
            index=0,
            transactions=[genesis_tx],
            previous_hash="0" * 64,
            proposer="SYSTEM",
        )
        genesis.timestamp = 0
        genesis.hash = genesis.calculate_hash()
        genesis.finalize()
        self.chain.append(genesis)

    @property
    def last_block(self) -> Block:
        return self.chain[-1]

    def add_transaction(self, transaction: Transaction) -> bool:
        if transaction.sender != "SYSTEM" and not transaction.verify():
            return False
        self.pending_transactions.append(transaction)
        return True

    def create_block(self, proposer: str) -> Optional[Block]:
        if not self.pending_transactions:
            return None
        block = Block(
            index=len(self.chain),
            transactions=self.pending_transactions.copy(),
            previous_hash=self.last_block.hash,
            proposer=proposer,
        )
        return block

    def add_block(self, block: Block) -> bool:
        if block.previous_hash != self.last_block.hash:
            return False
        if block.index != len(self.chain):
            return False
        if not block.finalized:
            return False
        for tx in block.transactions:
            if tx.sender != "SYSTEM" and not tx.verify():
                return False
        self.chain.append(block)
        tx_ids = {tx.tx_id for tx in block.transactions}
        self.pending_transactions = [
            tx for tx in self.pending_transactions
            if tx.tx_id not in tx_ids
        ]
        return True

    def validate_chain(self) -> bool:
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]
            if current.previous_hash != previous.hash:
                return False
            if current.calculate_hash() != current.hash:
                return False
        return True

    def get_balance(self, address: str) -> float:
        balance = 0.0
        for block in self.chain:
            for tx in block.transactions:
                if tx.receiver == address:
                    balance += tx.amount
                if tx.sender == address:
                    balance -= tx.amount
        return balance

    def to_dict(self) -> dict:
        return {
            "chain": [block.to_dict() for block in self.chain],
            "pending_transactions": [tx.to_dict() for tx in self.pending_transactions],
            "length": len(self.chain),
        }
