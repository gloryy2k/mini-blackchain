import hashlib
import json
import time
import base64


class Transaction:
    def __init__(self, sender: str, receiver: str, amount: float,
                 sender_public_key: str = None, signature: str = None):
        self.sender = sender
        self.receiver = receiver
        self.amount = amount
        self.timestamp = time.time()
        self.sender_public_key = sender_public_key
        self.signature = signature

    @property
    def tx_id(self) -> str:
        data = f"{self.sender}{self.receiver}{self.amount}{self.timestamp}"
        return hashlib.sha256(data.encode()).hexdigest()

    def get_sign_data(self) -> str:
        return json.dumps({
            "sender": self.sender,
            "receiver": self.receiver,
            "amount": self.amount,
            "timestamp": self.timestamp,
        }, sort_keys=True)

    def sign(self, wallet):
        sig_bytes = wallet.sign(self.get_sign_data())
        self.signature = base64.b64encode(sig_bytes).decode()
        self.sender_public_key = wallet.get_public_key_pem()

    def verify(self) -> bool:
        if self.sender == "SYSTEM":
            return True
        if not self.signature or not self.sender_public_key:
            return False
        from .wallet import Wallet
        sig_bytes = base64.b64decode(self.signature)
        return Wallet.verify_signature(
            self.sender_public_key, self.get_sign_data(), sig_bytes
        )

    def to_dict(self) -> dict:
        return {
            "tx_id": self.tx_id,
            "sender": self.sender,
            "receiver": self.receiver,
            "amount": self.amount,
            "timestamp": self.timestamp,
            "sender_public_key": self.sender_public_key,
            "signature": self.signature,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Transaction":
        tx = cls(
            sender=data["sender"],
            receiver=data["receiver"],
            amount=data["amount"],
            sender_public_key=data.get("sender_public_key"),
            signature=data.get("signature"),
        )
        tx.timestamp = data["timestamp"]
        return tx
