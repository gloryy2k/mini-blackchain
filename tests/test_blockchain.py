import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.wallet import Wallet
from core.transaction import Transaction
from core.block import Block
from core.blockchain import Blockchain
from consensus.voting import VotingManager, VoteType


def test_wallet_creation():
    wallet = Wallet()
    assert wallet.address is not None
    assert len(wallet.address) == 40
    print("[PASS] Wallet creation")


def test_transaction_signing():
    wallet = Wallet()
    tx = Transaction(sender=wallet.address, receiver="recipient_addr", amount=10.0)
    tx.sign(wallet)
    assert tx.verify() is True
    print("[PASS] Transaction signing & verification")


def test_transaction_tamper_detection():
    wallet = Wallet()
    tx = Transaction(sender=wallet.address, receiver="recipient_addr", amount=10.0)
    tx.sign(wallet)
    tx.amount = 999
    assert tx.verify() is False
    print("[PASS] Tamper detection")


def test_blockchain_genesis():
    bc = Blockchain()
    assert len(bc.chain) == 1
    assert bc.chain[0].index == 0
    assert bc.chain[0].finalized is True
    print("[PASS] Genesis block")


def test_blockchain_add_block():
    bc = Blockchain()
    wallet = Wallet()
    tx = Transaction(sender=wallet.address, receiver="recipient", amount=5.0)
    tx.sign(wallet)
    bc.add_transaction(tx)

    block = bc.create_block(proposer="node_1")
    assert block is not None
    block.finalize()
    assert bc.add_block(block) is True
    assert len(bc.chain) == 2
    print("[PASS] Add block to chain")


def test_chain_validation():
    bc = Blockchain()
    assert bc.validate_chain() is True

    wallet = Wallet()
    tx = Transaction(sender=wallet.address, receiver="r", amount=1.0)
    tx.sign(wallet)
    bc.add_transaction(tx)
    block = bc.create_block("node_1")
    block.finalize()
    bc.add_block(block)
    assert bc.validate_chain() is True
    print("[PASS] Chain validation")


def test_voting_consensus_approve():
    bc = Blockchain()
    wallet = Wallet()
    tx = Transaction(sender=wallet.address, receiver="r", amount=1.0)
    tx.sign(wallet)
    bc.add_transaction(tx)
    block = bc.create_block("node_1")

    vm = VotingManager(total_nodes=4)
    vm.start_round(block)
    vm.vote("node_1", True)
    vm.vote("node_2", True)
    vm.vote("node_3", True)

    assert block.finalized is True
    print("[PASS] Voting consensus - approved (3/4)")


def test_voting_consensus_reject():
    bc = Blockchain()
    wallet = Wallet()
    tx = Transaction(sender=wallet.address, receiver="r", amount=1.0)
    tx.sign(wallet)
    bc.add_transaction(tx)
    block = bc.create_block("node_1")

    vm = VotingManager(total_nodes=4)
    vm.start_round(block)
    vm.vote("node_1", True)
    vm.vote("node_2", False)
    vm.vote("node_3", False)

    assert block.finalized is False
    print("[PASS] Voting consensus - rejected (1/4 approve)")


def test_balance_tracking():
    bc = Blockchain()
    reward_tx = Transaction(sender="SYSTEM", receiver="alice", amount=100.0)
    bc.add_transaction(reward_tx)
    block = bc.create_block("node_1")
    block.finalize()
    bc.add_block(block)

    assert bc.get_balance("alice") == 100.0
    print("[PASS] Balance tracking")


if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("  Mini Blockchain - Test Suite")
    print("=" * 50 + "\n")

    test_wallet_creation()
    test_transaction_signing()
    test_transaction_tamper_detection()
    test_blockchain_genesis()
    test_blockchain_add_block()
    test_chain_validation()
    test_voting_consensus_approve()
    test_voting_consensus_reject()
    test_balance_tracking()

    print("\n" + "=" * 50)
    print("  All tests passed!")
    print("=" * 50 + "\n")
