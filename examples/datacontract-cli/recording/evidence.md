# Evidence — datacontract-cli-take2

Evidence id: `sha256:0ec182d0efa4075caf2cd887787d7dc3ed18bc3f768988d36b9b75bffcaa3891`  
Made with EKOS Witness 0.1.0 (22dc18a-dirty) at 2026-12-10T19:06:11+01:00  
Linux-6.8.0-149-generic-x86_64-with-glibc2.35 · Python 3.10.12 · ffmpeg version 4.4.2-0ubuntu0.22.04.1 Copyright (c) 2000-2021 the FFmpeg developers  
89 files, 0 warning(s)

## 00-title — Data contracts, tested on real data

- `steps/00-title/shot-1.png` `c2c729109b23` ← card `steps/00-title/card.html`, 2026-12-10T18:55:59+01:00

## 01-data — The data and the tool

Commands as run:

```
datacontract --version && head -6 orders.csv && wc -l orders.csv
```

- `steps/01-data/shot-1-1.png` `b79d0fa5e29e` ← output `steps/01-data/output-1.txt` (lines 1–8), 2026-12-10T18:56:00+01:00

## 02-import — Import a contract from the CSV

Commands as run:

```
datacontract import csv --source orders.csv --no-examples --output datacontract.yaml --id orders --owner sales-analytics
cat datacontract.yaml
```

- `steps/02-import/shot-1-1.png` `a46777fd8306` ← output `steps/02-import/output-1.txt` (lines 1–1), 2026-12-10T18:56:01+01:00
- `steps/02-import/shot-2-1.png` `fa9ad2992be0` ← output `steps/02-import/output-2.txt` (lines 1–27), 2026-12-10T18:56:02+01:00
- `steps/02-import/shot-2-2.png` `46bca519a1b7` ← output `steps/02-import/output-2.txt` (lines 28–47), 2026-12-10T18:56:02+01:00

## 03-tighten — Tighten it, then lint it

Commands as run:

```
cp datacontract.yaml datacontract.imported.yaml && python3 tighten.py datacontract.yaml
diff -u --color=always datacontract.imported.yaml datacontract.yaml
datacontract lint datacontract.yaml
```

- `steps/03-tighten/shot-1-1.png` `f803171949b7` ← output `steps/03-tighten/output-1.txt` (lines 1–27), 2026-12-10T18:56:03+01:00
- `steps/03-tighten/shot-1-2.png` `dacdcb1a45ec` ← output `steps/03-tighten/output-1.txt` (lines 28–53), 2026-12-10T18:56:03+01:00
- `steps/03-tighten/shot-2-1.png` `35a80be4af52` ← output `steps/03-tighten/output-2.txt` (lines 1–6), 2026-12-10T18:56:04+01:00

## 04-test — Test the contract against the data

Commands as run:

```
datacontract test datacontract.yaml
```

- `steps/04-test/shot-1-1.png` `80072d8cedaa` ← output `steps/04-test/output-1.txt` (lines 1–22), 2026-12-10T18:56:06+01:00

## 05-bad — A bad delivery

Commands as run:

```
sed -n '/# BAD/,/does not allow/p' make_data.py
python3 make_data.py orders.csv bad
datacontract test datacontract.yaml
```

- `steps/05-bad/shot-1-1.png` `a18b7bacf59a` ← output `steps/05-bad/output-1.txt` (lines 1–5), 2026-12-10T18:56:07+01:00
- `steps/05-bad/shot-2-1.png` `e2796b0bf4ea` ← output `steps/05-bad/output-2.txt` (lines 1–23), 2026-12-10T18:56:09+01:00
- `steps/05-bad/shot-2-2.png` `af3060f31413` ← output `steps/05-bad/output-2.txt` (lines 24–29), 2026-12-10T18:56:10+01:00

## 06-breaking — A breaking change, before it ships

Commands as run:

```
python3 propose_v2.py datacontract.yaml datacontract-v2.yaml
diff -u --color=always datacontract.yaml datacontract-v2.yaml
datacontract breaking datacontract.yaml datacontract-v2.yaml 2>&1 | head -12
```

- `steps/06-breaking/shot-1-1.png` `5aa5574b5191` ← output `steps/06-breaking/output-1.txt` (lines 1–27), 2026-12-10T18:56:10+01:00
- `steps/06-breaking/shot-1-2.png` `47c903042503` ← output `steps/06-breaking/output-1.txt` (lines 28–32), 2026-12-10T18:56:10+01:00
- `steps/06-breaking/shot-2-1.png` `a622dd0c7018` ← output `steps/06-breaking/output-2.txt` (lines 1–11), 2026-12-10T18:56:12+01:00

## 07-export — Export to SQL and HTML

Commands as run:

```
datacontract export sql datacontract.yaml --dialect postgres
datacontract export html datacontract.yaml --output orders.html
```

- `steps/07-export/shot-1-1.png` `0de100df7aa9` ← output `steps/07-export/output-1.txt` (lines 1–9), 2026-12-10T18:56:13+01:00
- `steps/07-export/shot-2.png` `c2216c246eed` ← http://localhost:47707/orders.html, 2026-12-10T18:56:17+01:00
- `steps/07-export/shot-3.png` `66a1dd06a4b4` ← http://localhost:47707/orders.html, 2026-12-10T18:56:20+01:00

## 08-recap — What we saw

- `steps/08-recap/shot-1.png` `3de14db5dd62` ← card `steps/08-recap/card.html`, 2026-12-10T18:56:21+01:00

Verify: `witness evidence --verify` in the demo folder recomputes every hash.
