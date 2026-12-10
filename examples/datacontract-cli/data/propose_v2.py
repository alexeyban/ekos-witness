#!/usr/bin/env python3
"""Version 2 as a producer might propose it: order_date becomes ordered_at (a timestamp), currency is added."""
import sys

import yaml

c = yaml.safe_load(open(sys.argv[1]))
c["version"] = "2.0.0"
props = c["schema"][0]["properties"]
for p in props:
    if p["name"] == "order_date":
        p.update(name="ordered_at", physicalType="TIMESTAMP", logicalType="timestamp")
props.append({"name": "currency", "physicalType": "VARCHAR", "logicalType": "string", "required": False})
yaml.safe_dump(c, open(sys.argv[2], "w"), sort_keys=False)
