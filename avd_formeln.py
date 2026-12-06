"""Geschlossene Formeln des Modells (Leerlauf: kaum Last, also keine Wartezeit) und Pollaczek-Khinchine für zwei Server.

Die Formeln sind Anker und Nachrechnung, nicht die Simulation: Sie gelten im Leerlauf (Last gegen null) und für höchstens zwei Kopien je Anfrage.
Bei Last ρ = 0,5 weicht die Zweitkopie auf freie Server nur um höchstens 0,03 Prozentpunkte von h + (1 − h)·s² ab, bei ρ = 0,8 deutlich mehr
(`tests/test_claims.py`).
"""

import math

from avd_scenario import verlangsamung


def beide_langsam(p, alpha):
    """Wahrscheinlichkeit, dass beide Starts einer Anfrage langsam sind: h + (1 − h)·s²."""
    h, s = verlangsamung(p, alpha)
    return h + (1.0 - h) * s * s


def ueber_frist_langsam(F, D, ist_langsam):
    """P(X + D·ist_langsam > F) mit X ~ Exp(1)."""
    if not ist_langsam:
        return math.exp(-F)
    return math.exp(-(F - D)) if F > D else 1.0


def ueber_einzeln(F, p, D):
    """Anteil über der Frist F bei einem Start je Anfrage (jede Ursache gleich): p·P(X + D > F) + (1 − p)·P(X > F)."""
    return p * ueber_frist_langsam(F, D, True) + (1.0 - p) * ueber_frist_langsam(F, D, False)


def ueber_sofort(F, p, alpha, D):
    """Leerlauf, Zweitkopie sofort: T = X + D, wenn beide Starts langsam sind, sonst T = X."""
    pm = beide_langsam(p, alpha)
    return pm * ueber_frist_langsam(F, D, True) + (1.0 - pm) * ueber_frist_langsam(F, D, False)


def ueber_zweitkopie_nach_tau(tau, p, alpha, F, D):
    """Leerlauf, Zweitkopie nach Wartezeit τ, beide laufen weiter: T = X + min(D·I1, τ + D·I2)."""
    h, s = verlangsamung(p, alpha)
    p11 = h + (1.0 - h) * s * s
    p10 = (1.0 - h) * s * (1.0 - s)

    def ueber(y):                     # P(X + y > F)
        return math.exp(-(F - y)) if F > y else 1.0

    return (1.0 - p11 - p10) * ueber(0.0) + p10 * ueber(min(D, tau)) + p11 * ueber(D)


def ueber_neustart_nach_tau(tau, p, alpha, F):
    """Leerlauf, Neustart nach τ < F, Voraussetzung F = D: wer bei τ nicht fertig ist, beginnt von vorn: T = τ + X + D·I2.

    q_ij: erster Start (i) und neuer Start (j) langsam. P(T > F) = q00·e^(−max(τ, F−τ)) + q01·e^(−τ) + q10·e^(−(F−τ)) + q11.
    """
    h, s = verlangsamung(p, alpha)
    q11 = h + (1.0 - h) * s * s
    q10 = q01 = (1.0 - h) * s * (1.0 - s)
    q00 = 1.0 - q11 - q10 - q01
    return q00 * math.exp(-max(tau, F - tau)) + q01 * math.exp(-tau) + q10 * math.exp(-(F - tau)) + q11


def quantil_leerlauf(q_oben, beide, D):
    """Quantil t mit P(T > t) = q_oben für T = X + D mit Wahrscheinlichkeit `beide`, sonst X (Bisektion; stetig, aber sehr steil)."""
    def ueber(t):
        return (1.0 - beide) * math.exp(-t) + beide * (math.exp(D - t) if t > D else 1.0)

    lo, hi = 0.0, D + 60.0
    for _ in range(100):
        mid = (lo + hi) / 2.0
        lo, hi = (mid, hi) if ueber(mid) > q_oben else (lo, mid)
    return hi


def alpha_unter_ein_prozent(p):
    """Kleinstes α, ab dem weniger als 1 % der Anfragen zwei langsame Starts haben (dort fällt das 99-%-Quantil steil)."""
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        lo, hi = (mid, hi) if beide_langsam(p, mid) > 0.01 else (lo, mid)
    return hi


def pk_mittel(rate, anteil_langsam, D):
    """Mittlere Antwortzeit einer M/G/1-Schlange mit Dauer X + D·I, P(I = 1) = anteil_langsam (Pollaczek-Khinchine); None bei Last ≥ 1."""
    es = 1.0 + anteil_langsam * D
    es2 = 2.0 + 2.0 * anteil_langsam * D + anteil_langsam * D * D
    last = rate * es
    if last >= 1.0:
        return None, last
    return es + rate * es2 / (2.0 * (1.0 - last)), last


def zwei_server_mittel(rho, p, alpha, D):
    """Zwei Server, Last ρ: (eine Kopie zufällig, sofort verdoppeln mit sofortigem Abbruch), je als (Mittel, Last der Schlange).

    Sofort verdoppeln ist eine einzige M/G/1-Schlange, deren Dauer das Minimum der beiden Kopien ist (X + D, wenn beide langsam sind).
    """
    rate_gesamt = 2.0 * rho / (1.0 + p * D)
    einzeln = pk_mittel(rate_gesamt / 2.0, p, D)
    doppelt = pk_mittel(rate_gesamt, beide_langsam(p, alpha), D)
    return einzeln, doppelt


def fanout_leerlauf(q, m):
    """Anteil der Nutzeranfragen, bei denen mindestens eine von m unabhängigen Teilanfragen mit Überschreitungswahrscheinlichkeit q zu spät ist."""
    return 1.0 - (1.0 - q) ** m


def erlang_c(n, a):
    """Wahrscheinlichkeit zu warten in der M/M/n-Schlange mit Angebot a = λ/μ < n (Orakel für p = 0)."""
    term, summe = 1.0, 1.0
    for k in range(1, n):
        term *= a / k
        summe += term
    term *= a / n
    last = term * n / (n - a)
    return last / (summe + last)
