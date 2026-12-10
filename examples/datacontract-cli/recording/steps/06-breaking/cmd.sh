python3 propose_v2.py datacontract.yaml datacontract-v2.yaml
diff -u --color=always datacontract.yaml datacontract-v2.yaml
datacontract breaking datacontract.yaml datacontract-v2.yaml 2>&1 | head -12
