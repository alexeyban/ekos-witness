#!/usr/bin/env python3
"""200 orders, seeded so every run gives the same file.

    make_data.py orders.csv          a clean delivery
    make_data.py orders.csv bad      the same delivery with four planted problems (see BAD below)
"""
import csv
import random
import sys

random.seed(42)
rows = []
for i in range(1, 201):
    rows.append({"order_id": f"ORD-{i:04d}", "customer_id": f"C{random.randint(1, 40):03d}",
                 "order_date": f"2026-11-{random.randint(1, 30):02d}",
                 "status": random.choice(["placed", "shipped", "delivered"]),
                 "amount": f"{random.uniform(5, 500):.2f}"})
if len(sys.argv) > 2 and sys.argv[2] == "bad":
    # BAD: the four problems the contract test should find
    rows[17]["amount"] = "-12.50"                     # a negative amount
    rows[103]["customer_id"] = ""                     # a missing customer
    rows[150]["order_id"] = rows[149]["order_id"]     # a duplicate order id
    rows[60]["status"] = "refunded"                   # a status the contract does not allow
w = csv.DictWriter(open(sys.argv[1], "w", newline=""), fieldnames=list(rows[0]))
w.writeheader()
w.writerows(rows)
