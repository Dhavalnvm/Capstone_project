"""Column names for the 26-column C-MAPSS text files."""
UNIT, CYCLE = "unit", "cycle"
OP_COLS = ["op1", "op2", "op3"]
SENSOR_COLS = [f"s{i}" for i in range(1, 22)]
COLUMNS = [UNIT, CYCLE, *OP_COLS, *SENSOR_COLS]
RUL, RUL_CAPPED = "rul", "rul_capped"
HEALTH = "health"