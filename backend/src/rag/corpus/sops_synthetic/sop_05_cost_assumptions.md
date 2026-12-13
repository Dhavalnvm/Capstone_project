> SYNTHETIC EXAMPLE: written for this demo project. Not a real airline, MRO or OEM procedure.

# SOP-05 Cost assumptions in the policy simulator (synthetic)
C-MAPSS contains no cost data, so every cost here is an assumption. A planned removal costs 1.0 unit. Wasted life is valued at 1.0 per 200 unused cycles. An in-service failure (aircraft on ground) costs the AOG ratio times one removal.
The ratio is swept over [1, 2, 5, 10, 20, 50] rather than fixed, because the true ratio depends on the operator.
The simulator replays held-out run-to-failure engines under three policies: a fixed schedule, a p10 threshold, and an oracle that removes just before true failure.
