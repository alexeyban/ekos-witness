#!/usr/bin/env python3
"""What a data owner changes after `datacontract import`: a name, real bounds instead of the sample's
min/max, the allowed statuses, a row-count floor."""
import sys

import yaml

f = sys.argv[1]
c = yaml.safe_load(open(f))
c["name"], c["status"] = "Orders", "active"
t = c["schema"][0]
t["description"] = "One row per customer order."
props = {p["name"]: p for p in t["properties"]}
props["amount"]["logicalTypeOptions"] = {"minimum": 0, "maximum": 10000}
props["status"]["quality"] = [{"type": "library", "metric": "invalidValues",
                               "arguments": {"validValues": ["placed", "shipped", "delivered", "cancelled"]},
                               "mustBe": 0, "description": "Only known order statuses"}]
t["quality"] = [{"type": "library", "metric": "rowCount", "mustBeGreaterThan": 0,
                 "description": "The file is not empty"}]
yaml.safe_dump(c, open(f, "w"), sort_keys=False)
