"""Zufall: gleicher Zufalls-Seed gleiche Ausgabe, getrennte Ströme je Zweck, Zeit je Ziehung; Eingaben sind gemeinsame Zufallszahlen aller Regeln."""

import time

import numpy as np

import avd_scenario as S
import avd_zufall as Z


def test_gleicher_zufalls_seed_gleicher_strom_anderer_seed_anderer():
    assert np.array_equal(Z.strom(7, Z.ANKUNFT).random(50), Z.strom(7, Z.ANKUNFT).random(50))
    assert not np.array_equal(Z.strom(7, Z.ANKUNFT).random(50), Z.strom(8, Z.ANKUNFT).random(50))


def test_die_zwecke_haben_getrennte_stroeme():
    zwecke = [v for k, v in vars(Z).items() if k.isupper() and isinstance(v, int)]
    assert len(zwecke) == len(set(zwecke))
    ersten = {z: tuple(Z.strom(7, z).random(3)) for z in zwecke}
    assert len(set(ersten.values())) == len(zwecke)


def test_eine_aenderung_von_alpha_laesst_ankuenfte_und_grunddauern_gleich():
    a, b = S.eingaben(5, 2000, alpha=0.0), S.eingaben(5, 2000, alpha=1.0)
    assert a.an == b.an and a.X == b.X and a.a == b.a and a.b == b.b


def test_exponentialziehungen_haben_mittel_eins_und_sind_schnell():
    t = time.perf_counter()
    x = Z.strom(7, Z.GRUNDZEIT).exponential(1.0, 1_000_000)
    assert time.perf_counter() - t < 5.0
    assert abs(x.mean() - 1.0) < 0.01 and abs(x.var() - 1.0) < 0.02


def test_ankunftsrate_folgt_der_last():
    for rho in (0.2, 0.5, 0.8):
        e = S.eingaben(3, 50_000, n=20, rho=rho, p=0.05, D=10.0, alpha=1.0)
        rate = e.N / e.an[-1]
        assert abs(rate - rho * 20 / (1 + 0.05 * 10)) / rate < 0.02
