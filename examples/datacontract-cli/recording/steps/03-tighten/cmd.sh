cp datacontract.yaml datacontract.imported.yaml && python3 tighten.py datacontract.yaml
diff -u --color=always datacontract.imported.yaml datacontract.yaml
datacontract lint datacontract.yaml
