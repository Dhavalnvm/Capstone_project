> SYNTHETIC EXAMPLE: written for this demo project. Not a real airline, MRO or OEM procedure.

# SOP-02 Removal criteria (synthetic)
Remove an engine when its p10 RUL falls to the removal margin chosen by planning. The simulator compares margins of 0 to 40 cycles.
Rules of thumb for this demo: a critical alert (p10 RUL <= 15) means remove at the next opportunity. A warning (p10 RUL <= 30) means plan the removal. A watch never triggers removal on its own.
Always use p10, not the median (p50). Removing on the median accepts roughly a 50% chance that the engine is already past its predicted life.
