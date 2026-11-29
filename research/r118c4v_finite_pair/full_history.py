from pathlib import Path
import history
D=Path(__file__).resolve().parent
history.D=D/'full'
history.D.mkdir(exist_ok=False)
history.main(1773)
