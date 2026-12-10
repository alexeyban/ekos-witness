sed -n '/# BAD/,/does not allow/p' make_data.py
python3 make_data.py orders.csv bad
datacontract test datacontract.yaml
