from __future__ import annotations

from math import sqrt, isclose
from fractions import Fraction
from typing import Dict

from flask import Flask, render_template

app = Flask(__name__, static_folder="static", template_folder="templates")

# ---------- Helpers ----------

def simplify_ratio(num: float, den: float, max_den: int = 100000) -> tuple[int, int]:
    """Return (n, d) simplified; prefers exact ints if possible, otherwise a tight rational."""
    try:
        f = Fraction(num, den).limit_denominator(max_den)
    except TypeError:
        f = Fraction(str(num)) / Fraction(str(den))
        f = f.limit_denominator(max_den)
    return f.numerator, f.denominator

def nth_root_fraction(numer: int, denom: int, n: int) -> tuple[int | None, int | None]:
    """
    If (numer/denom) is a perfect n-th power of a rational (a/b)^n, return (a,b).
    Else return (None, None).
    """
    # factor perfect integer root (integer nth root check)
    def int_nth_root(x: int, n: int) -> int | None:
        r = round(x ** (1.0 / n))
        if max(0, r) ** n == x:
            return r
        if max(0, r - 1) ** n == x:
            return r - 1
        if (r + 1) ** n == x:
            return r + 1
        return None

    a = int_nth_root(numer, n)
    b = int_nth_root(denom, n)
    if a is not None and b is not None:
        return a, b
    return None, None

def nth_root_as_fraction(num: int, den: int, n: int, max_den: int = 1000) -> tuple[int, int, bool]:
    """
    Try to express (num/den)^(1/n) as a simple fraction.
    Returns (top, bottom, exact).
    """
    # exact rational root?
    a, b = nth_root_fraction(num, den, n)
    if a is not None:
        return a, b, True

    # approximate rational root if not exact
    val = (num / den) ** (1.0 / n)
    approx = Fraction(val).limit_denominator(max_den)
    return approx.numerator, approx.denominator, False

def pretty_percent(x: float, places: int = 2) -> str:
    if isclose(x, round(x)):
        return str(int(round(x)))
    return f"{x:.{places}f}"

# ---------- Template 1 (Trigonometry / Pythagoras) ----------

def trig_context(base: float, hyp: float) -> Dict[str, str]:
    ab2 = hyp * hyp - base * base
    if ab2 <= 0:
        raise ValueError("Invalid inputs: AC^2 must be > BC^2")
    ab = sqrt(ab2)

    # Fractions: sec(C)=AC/BC, cot(A)=AB/BC, sum=(AC+AB)/BC
    sec_num, sec_den = int(hyp), int(base) if float(base).is_integer() else base
    cot_num = int(ab) if float(ab).is_integer() else round(ab, 2)
    cot_den = int(base) if float(base).is_integer() else base

    # Sum simplification if integers
    sum_num = hyp + ab
    sum_den = base
    if float(sum_num).is_integer() and float(sum_den).is_integer():
        n, d = simplify_ratio(int(sum_num), int(sum_den))
        answer = f"{n} / {d}"
    else:
        answer = f"{sum_num / sum_den:.4f}"

    diff = hyp - base
    strip_diff = int(diff) if float(diff).is_integer() else round(diff, 2)
    is_trip = float(ab).is_integer() and (int(hyp) ** 2 == int(base) ** 2 + int(ab) ** 2)
    trip_text = (
        f"{int(ab)}, {int(base)}, {int(hyp)} is a Pythagorean triplet"
        if is_trip
        else "Not an exact integer triplet"
    )

    ctx = {
        "STRIP_DIFF": strip_diff,
        "BOX_LINE1": f"{int(hyp)} - {int(base)} = {strip_diff}     {int(hyp)}² - {int(base)}² = {int(round(ab))}²",
        "BOX_LINE3": trip_text,
        "SEC_C_NUM": sec_num,
        "SEC_C_DEN": int(base),
        "COT_A_NUM": cot_num,
        "COT_A_DEN": int(base),
        "ANSWER": answer,
        "AB_LABEL": f"{int(ab) if float(ab).is_integer() else round(ab,2)} cm",
        "BC_LABEL": f"{int(base)} cm",
        "AC_LABEL": f"{int(hyp)} cm",
    }
    return ctx

# ---------- Template 2 (Compound Interest) ----------

def ci_context_find_rate(P: float, A: float, t_years: int | float, years2: int | float) -> Dict[str, str]:
    """
    Given P, A, t: solve for r using (A/P) = (1 + r/100)^t
    Then compute amount for years2 using same rate.
    Also produce clean fraction steps for the template.
    """
    ratio = A / P
    # simplify A/P
    top, bottom = simplify_ratio(A, P)

    # try to express (A/P)^(1/t) as a rational a/b
    root_top, root_bottom, exact = nth_root_as_fraction(top, bottom, int(round(t_years)))

    # rate computation from (1 + r/100) = root_top / root_bottom
    r_fraction = Fraction(root_top - root_bottom, root_bottom)  # r/100
    r_percent = r_fraction * 100
    r_percent_float = float(r_percent)

    # in case we approximated the root, ensure rate % stays sensible
    r_percent_str = pretty_percent(r_percent_float)

    # compute 2nd duration amount: A2 = P * (1 + r/100)^(years2) = P * (root_top/root_bottom)^(years2)
    A2 = P * (root_top / root_bottom) ** years2
    A2_str = pretty_percent(A2, 0)

    ctx = {
        # left top line
        "PRINCIPAL": pretty_percent(P, 0),
        "TIME_YEARS": int(round(t_years)),
        "AMOUNT": pretty_percent(A, 0),

        # middle fraction steps
        "FRACTION_TOP": top,
        "FRACTION_BOTTOM": bottom,

        # nth root (square if t=2, cube if t=3, etc.)
        "ROOT_TOP": root_top,
        "ROOT_BOTTOM": root_bottom,

        # rate computation r = ((a-b)/b)*100
        "RATE_TOP": (root_top - root_bottom),
        "RATE_BOTTOM": root_bottom,
        "RATE_PERCENT": r_percent_str,

        # right column extra: compute for YEARS_2
        "YEARS_2": int(round(years2)),
        "AMOUNT_2_YEARS": A2_str,
    }
    return ctx

# ---------- Routes (calculated, not hard-coded) ----------

@app.get("/")
def index():
    return """
    <h2>Math Template Renderer (calculated)</h2>
    <ul>
        <li><a href='/trig1'>Template 1 - Trig Example 1 (7-24-25)</a></li>
        <li><a href='/trig2'>Template 1 - Trig Example 2 (9-40-41)</a></li>
        <li><a href='/ci1'>Template 2 - CI Example 1 (P=12000, A=20736, t=3)</a></li>
        <li><a href='/ci2'>Template 2 - CI Example 2 (P=5000, A=6050, t=2)</a></li>
    </ul>
    """

# Template 1 — computed
@app.get("/trig1")  # 7-24-25 → base=24, hyp=25
def trig1():
    ctx = trig_context(base=24, hyp=25)
    return render_template("template1_trig.html", **ctx)

@app.get("/trig2")  # 9-40-41 → base=40, hyp=41
def trig2():
    ctx = trig_context(base=40, hyp=41)
    return render_template("template1_trig.html", **ctx)

# Template 2 — computed
@app.get("/ci1")  # P=12000, A=20736, t=3 → r=20%, amount for 2 years
def ci1():
    ctx = ci_context_find_rate(P=12000, A=20736, t_years=3, years2=2)
    return render_template("template2_interest.html", **ctx)

@app.get("/ci2")  # P=5000, A=6050, t=2 → r=10%, amount for 3 years
def ci2():
    ctx = ci_context_find_rate(P=5000, A=6050, t_years=2, years2=3)
    return render_template("template2_interest.html", **ctx)

if __name__ == "__main__":
    app.run(debug=True)
