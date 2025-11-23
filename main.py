from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, validator
from typing import Dict

app = FastAPI(
    title="Simple Bank API",
    description="A simple banking API with authentication and transfers (in-memory).",
    version="1.0.0",
)

# Fake DB
db: Dict[str, Dict[str, float]] = {
    "nabia": {"pin_number": "1234", "bank_balance": 1500.0},
    "ayesha": {"pin_number": "5678", "bank_balance": 500.0},
    "muntaha": {"pin_number": "9876", "bank_balance": 10000.0},
}

# ------------ Models ------------ #

class BalanceResponse(BaseModel):
    name: str
    bank_balance: float


class TransferRequest(BaseModel):
    sender_name: str = Field(..., description="Name of sender")
    recipients_name: str = Field(..., description="Name of recipient")
    amount: float = Field(..., gt=0, description="Amount of money to send")

    @validator("sender_name", "recipients_name")
    def clean_names(cls, value):
        return value.strip().lower()


class TransferResponse(BaseModel):
    sender: str
    recipient: str
    amount: float
    sender_balance_after: float
    recipient_balance_after: float
    message: str


# Helper
def normalize(name: str):
    return name.strip().lower()


# ------------ ROOT ------------ #
@app.get("/")
def root():
    return {"message": "Welcome! Visit /docs to test the Bank API."}


# ------------ AUTHENTICATE ------------ #
@app.get("/authenticate", response_model=BalanceResponse)
def authenticate(name: str, pin_number: str):
    key = normalize(name)
    user = db.get(key)

    if not user:
        raise HTTPException(404, f"User '{name}' not found.")

    if user["pin_number"] != pin_number:
        raise HTTPException(401, "Invalid PIN. Authentication failed.")

    return BalanceResponse(name=name, bank_balance=user["bank_balance"])


# ------------ CHECK BALANCE ------------ #
@app.get("/check-balance", response_model=BalanceResponse)
def check_balance(name: str, pin_number: str):
    key = normalize(name)
    user = db.get(key)

    if not user:
        raise HTTPException(404, f"User '{name}' not found.")

    if user["pin_number"] != pin_number:
        raise HTTPException(401, "Invalid PIN. Cannot check balance.")

    return BalanceResponse(name=name, bank_balance=user["bank_balance"])


# ------------ BANK TRANSFER  ------------ #
@app.post("/bank-transfer")
def bank_transfer(sender: str, sender_pin: str, recipient: str, amount: float):
    sender_key = sender.strip().lower()
    recipient_key = recipient.strip().lower()

    sender_user = db.get(sender_key)
    recipient_user = db.get(recipient_key)

    if not sender_user:
        raise HTTPException(status_code=404, detail=f"Sender '{sender}' not found.")
    if sender_user["pin_number"] != sender_pin:
        raise HTTPException(status_code=401, detail="Invalid PIN for sender.")
    if not recipient_user:
        raise HTTPException(status_code=404, detail=f"Recipient '{recipient}' not found.")
    if sender_user["bank_balance"] < amount:
        raise HTTPException(status_code=400, detail="Insufficient balance.")

    # Perform transfer
    sender_user["bank_balance"] -= amount
    recipient_user["bank_balance"] += amount

    return {
        "sender": sender,
        "recipient": recipient,
        "amount": amount,
        "sender_balance_after": sender_user["bank_balance"],
        "recipient_balance_after": recipient_user["bank_balance"],
        "message": f"{amount} transferred from {sender} to {recipient}."
    }