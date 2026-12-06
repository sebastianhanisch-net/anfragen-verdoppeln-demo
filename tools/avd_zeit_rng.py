"""Zeitmessung je Exponentialziehung: exakter ganzzahliger SplitMix64 (Vorlage des Portfolios, nur gelesen) gegen numpy `default_rng`.

Aufruf:  tools/py tools/avd_zeit_rng.py     (braucht das Website-Repo neben diesem Ordner; die Vorlage wird per Pfad geladen, nicht importiert)
Begründung der Wahl von numpy in `avd_zufall.py` und README. Die Zeit hängt von der Auslastung des Rechners ab.
"""

import importlib.util
import time
from pathlib import Path
import numpy as np

pfad = str(Path(__file__).resolve().parents[2] / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py")
spec = importlib.util.spec_from_file_location("rng_exact", pfad)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
g = m.SplitMix64(7)
n = 20000
t = time.perf_counter()
for _ in range(n):
    g.expovariate(1.0)
dt = time.perf_counter() - t
print(f"SplitMix64 exakt: {1e6 * dt / n:.1f} Mikrosekunden je Exponentialziehung ({n} Ziehungen)")
r = np.random.default_rng(7)
t = time.perf_counter()
x = r.exponential(1.0, 1_000_000)
dt2 = time.perf_counter() - t
print(f"numpy: {1e6 * dt2 / 1_000_000:.4f} Mikrosekunden je Ziehung")
print(f"Verhältnis {dt / n / (dt2 / 1_000_000):.0f}")
print(f"30.000 Anfragen mit je 3 Ziehungen: exakt {3 * 30000 * dt / n:.1f} s, numpy {3 * 30000 * dt2 / 1_000_000:.4f} s")
