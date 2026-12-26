import os
import csv

os.makedirs("data/bronze", exist_ok=True)
os.makedirs("data/gold", exist_ok=True)

# 1. Raw Wire Transfers (Simulating S3 Bronze ISO-20022/CSV logs)
# ACC_8821 executes 4 transfers just under $10,000 within 6 hours (Structuring/Smurfing)
wires = [
    ["tx_id", "sender_account_id", "receiver_entity", "amount", "currency", "timestamp"],
    ["TX_1001", "ACC_8821", "Apex_Trading_LLC", 9500.00, "USD", "2026-12-24 09:15:00"],
    ["TX_1002", "ACC_8821", "Apex_Trading_LLC", 9800.00, "USD", "2026-12-24 11:30:00"],
    ["TX_1003", "ACC_8821", "Apex_Trading_LLC", 9200.00, "USD", "2026-12-24 13:45:00"],
    ["TX_1004", "ACC_8821", "Apex_Trading_LLC", 9600.00, "USD", "2026-12-24 15:10:00"],
    ["TX_1005", "ACC_4410", "Global_Logistics_Inc", 45000.00, "USD", "2026-12-24 10:00:00"],
    ["TX_1006", "ACC_9902", "Nordic_Timber_AB", 3200.00, "USD", "2026-12-24 14:20:00"],
]

with open("data/bronze/wire_transfers.csv", "w", newline="") as f:
    csv.writer(f).writerows(wires)

# 2. Corporate KYC Registry
kyc = [
    ["account_id", "legal_name", "jurisdiction", "risk_rating", "onboarding_date"],
    ["ACC_8821", "Vanguard Meridian Imports", "US-DE", "Medium", "2025-03-12"],
    ["ACC_4410", "Global Logistics Inc", "UK", "Low", "2022-08-19"],
    ["ACC_9902", "Nordic Timber AB", "SE", "Low", "2021-11-04"],
]

with open("data/bronze/kyc_entities.csv", "w", newline="") as f:
    csv.writer(f).writerows(kyc)

print("Mock Bronze data generated in ./data/bronze/")
