#!/usr/bin/env python3
"""The LimitFables checker: python3 -E tools/check.py < jobs.json > puzzles.json

Nothing in a puzzle is trusted until it is checked here. For every draw from tools/templates.py:

1. The problem is rebuilt from the drawn values and solved again, independently, with sympy:
   a limit by sympy.limit from both sides, a derivative by sympy.diff, a definite integral or a
   series by sympy.integrate or sympy.summation, an optimum by solving f′ = 0. An antiderivative
   is checked the other way round: a choice is right only if it carries + C and differentiating
   it gives back the integrand. The template's own answer must match.
2. Each wrong choice must be wrong.
3. No two choices may be equal, in words or in value.

A draw that fails any check is thrown away and drawn again with the next seed. The counts of
rejected draws, by reason, come back with the puzzles. Needs sympy (1.14.0 in CI).

Input:  {"seed": "...", "slots": [{"template": "der-power", "label": "w0-1"}, ...]}
Output: {"puzzles": [...], "rejected": {"der-power": {"reason": count}}}
"""
import itertools
import json
import os
import random
import sys

import sympy as sp

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import templates as T  # noqa: E402

ATTEMPTS = 200
x, C, t, h, n = sp.symbols('x C t h n')


# ---------------------------------------------------------------- independent answers, with sympy

def limit_both(f, a):
    """The two-sided limit, or 'dne' when the sides disagree."""
    if a in (sp.oo, -sp.oo):
        return sp.limit(f, x, a)
    left, right = sp.limit(f, x, a, '-'), sp.limit(f, x, a, '+')
    return left if left == right else 'dne'


def series(term, start):
    """The sum of term(n) from n = start to ∞, or 'diverges'."""
    try:
        tail = sp.limit(term, n, sp.oo)
    except NotImplementedError:  # an alternating term such as (−2)ⁿ: look at its size
        tail = sp.limit(sp.Abs(term), n, sp.oo)
    if tail != 0:
        return 'diverges'
    s = sp.summation(term, (n, start, sp.oo))
    if s.has(sp.Sum) or not s.is_finite:
        return 'diverges'
    return sp.nsimplify(s) if s.is_number and not s.has(sp.pi) else s


def anti(f):
    """An antiderivative is checked by differentiating the choice: ('anti', integrand)."""
    return ('anti', f)


def best(f, lo=0):
    """The largest or smallest value of f at a critical point x > lo (there is one here)."""
    crit = [c for c in sp.solve(sp.diff(f, x), x) if c.is_real and c > lo]
    assert len(crit) == 1, crit
    return sp.simplify(f.subs(x, crit[0]))


def R(q):
    return sp.Rational(*q) if isinstance(q, list) else sp.Rational(q)


def truth(key, p):
    if key == 'lim-plug':
        return limit_both((x ** 2 + p['c']) / (x + p['d']), p['a'])
    if key == 'lim-recip':
        return limit_both(p['c'] / x ** p['p'], sp.oo)
    if key == 'lim-factor':
        return limit_both(sp.expand((x - p['a']) * (x + p['b'])) / (x - p['a']), p['a'])
    if key == 'lim-sin':
        fn = sp.sin if p['fn'] == 'sin' else sp.tan
        return limit_both(fn(p['k'] * x) / x, 0)
    if key == 'lim-infinity':
        return limit_both((p['a'] * x ** p['p'] + p['c']) / (p['b'] * x ** p['q'] + p['d']), sp.oo)
    if key == 'lim-jump':
        a = p['a']
        f = sp.Abs(x - a) / (x - a) if p['kind'] == 'abs' else 1 / (x - a)
        return limit_both(f, a)
    if key == 'der-power':
        return sp.diff(p['c'] * x ** p['n'], x)
    if key == 'der-poly':
        return sp.diff(p['a'] * x ** 2 + p['b'] * x + p['c'], x)
    if key == 'der-chain-trig':
        fn = sp.sin if p['fn'] == 'sin' else sp.cos
        return sp.diff(fn(p['k'] * x), x)
    if key == 'der-exp':
        return sp.diff(sp.exp(p['k'] * x), x)
    if key == 'der-ln':
        return sp.diff(sp.log(p['k'] * x), x)
    if key == 'der-product':
        g = {'exp': sp.exp(x), 'sin': sp.sin(x), 'cos': sp.cos(x)}[p['kind']]
        return sp.diff(x ** p['n'] * g, x)
    if key == 'der-chain-power':
        return sp.diff((p['a'] * x + p['b']) ** p['n'], x)
    if key == 'der-quotient':
        return sp.diff(x / (x + p['c']), x)
    if key == 'int-plus-c':
        return anti(p['c'] * x ** p['n'])
    if key == 'int-triangle':
        return sp.integrate(p['k'] * x, (x, 0, p['b']))
    if key == 'int-negative-power':
        return anti(p['c'] / x ** p['n'])
    if key == 'int-bounds':
        return sp.integrate(p['k'] * x, (x, p['a'], p['b']))
    if key == 'int-reverse-trig':
        fn = sp.cos if p['fn'] == 'cos' else sp.sin
        return anti(fn(p['k'] * x))
    if key == 'int-reverse-exp':
        return anti(sp.exp(p['k'] * x))
    if key == 'int-signed':
        return sp.integrate(x, (x, -p['a'], p['b']))
    if key == 'app-tangent':
        return sp.diff(x ** 2 + p['b'] * x + p['c'], x).subs(x, p['a'])
    if key == 'app-velocity':
        return sp.diff(p['a'] * t ** 2 + p['b'] * t, t).subs(t, p['T'])
    if key == 'app-area-between':
        k = p['k']
        lo, hi = sorted(sp.solve(sp.Eq(k * x, x ** 2), x))
        mid = (lo + hi) / 2
        top, bottom = (k * x, x ** 2) if (k * x - x ** 2).subs(x, mid) > 0 else (x ** 2, k * x)
        return sp.integrate(top - bottom, (x, lo, hi))
    if key == 'app-max-product':
        return best(x * (p['S'] - x))
    if key == 'app-wall':
        return best(x * (p['P'] - 2 * x))
    if key == 'app-rates':
        r = p['R'] + p['rate'] * t
        return sp.diff(sp.pi * r ** 2, t).subs(t, 0)
    if key == 'ser-geometric':
        return series(p['a'] * R(p['r']) ** n, 0)
    if key == 'ser-partial':
        return sp.summation(p['base'] ** n, (n, 0, p['n'] - 1))
    if key == 'ser-diverge':
        return series(p['a'] * R(p['r']) ** n, 0)
    if key == 'ser-repeating':
        base = 10 if p['kind'] == 'one' else 100
        return series(p['n'] * sp.Rational(1, base) ** n, 1)
    if key == 'ser-harmonic':
        if p['kind'] == 'odd':
            return series(1 / (2 * n - 1), 1)
        return series(1 / (p['m'] * n), p['s'])
    if key == 'ser-start':
        return series(R(p['r']) ** n, p['k'])
    if key == 'ser-telescope':
        return series(1 / (n * (n + p['gap'])), p['k'])
    if key == 'cap-tangent-line':
        f = x ** 2 + p['b'] * x
        a = p['a']
        return sp.expand(sp.diff(f, x).subs(x, a) * (x - a) + f.subs(x, a))
    if key == 'cap-ftc':
        G = sp.integrate(t ** 2 + p['c'], (t, p['a'], x))
        return sp.diff(G, x).subs(x, p['b'])
    if key == 'cap-difference-quotient':
        a = p['a']
        return sp.limit(((a + h) ** p['n'] - a ** p['n']) / h, h, 0)
    if key == 'cap-improper':
        v = sp.integrate(1 / x ** R(p['p']), (x, p['a'], sp.oo))
        return 'diverges' if not v.is_finite else v
    if key == 'cap-min-sum':
        return best(x + p['k'] / x)
    raise KeyError(f'no independent check for {key}')


# ---------------------------------------------------------------- comparisons

def same(a, b):
    """Two answers are equal: expressions, numbers, infinities, or text such as 'dne'.

    After the comparison in wayfinding's drafts/math-fables/build.py, with an antiderivative
    check: ('anti', f) equals a value that carries + C and whose derivative is f."""
    if isinstance(a, tuple) and not isinstance(b, tuple):
        a, b = b, a
    if isinstance(b, tuple):
        if isinstance(a, tuple):
            return a == b
        if isinstance(a, str):
            return False
        a = sp.sympify(a)
        return C in a.free_symbols and sp.simplify(sp.diff(a, x) - b[1]) == 0 and sp.diff(a, C) == 1
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    a, b = sp.sympify(a), sp.sympify(b)
    if a.has(sp.oo, -sp.oo, sp.zoo) or b.has(sp.oo, -sp.oo, sp.zoo):
        return a == b
    return sp.simplify(a - b) == 0


def problems(key, d):
    """Every reason this draw can't be used, or none."""
    out = []
    truth_ = truth(key, d['params'])
    label, value = d['right']
    if not same(value, truth_):
        out.append('right answer disagrees with sympy')
    if len(d['wrongs']) != 3:
        out.append('needs three wrong choices')
    for wl, wv, why in d['wrongs']:
        if same(wv, truth_):
            out.append('a wrong choice is actually right')
        if not why:
            out.append('a wrong choice names no mistake')
    labels = [label] + [w[0] for w in d['wrongs']]
    if len(set(labels)) != 4:
        out.append('two choices read the same')
    values = [value] + [w[1] for w in d['wrongs']]
    for i, j in itertools.combinations(range(4), 2):
        if same(values[i], values[j]):
            out.append('two choices are equal')
    return sorted(set(out))


# ---------------------------------------------------------------- making puzzles

def make(seed, slot, seen, rejected):
    key = slot['template']
    concept, level, maker = T.TEMPLATES[key]
    for attempt in range(ATTEMPTS):
        r = random.Random(f'{seed}:{slot["label"]}:{attempt}')
        try:
            d = maker(r)
        except T.Skip as e:
            reason = f'no clear puzzle ({e})'
        else:
            bad = problems(key, d)
            if not bad:
                order = r.sample(range(4), 4)
                options = [d['right'][0]] + [w[0] for w in d['wrongs']]
                choices = [options[i] for i in order]
                fingerprint = json.dumps([d['prompt'], sorted(choices)])
                if fingerprint not in seen:
                    seen.add(fingerprint)
                    why = {wl: m for wl, _, m in d['wrongs']}
                    # A choice that has its own colon is quoted, so its mistake still reads clearly.
                    notes = ' '.join(f'{"“" + c + "”" if ":" in c else c}: {why[c]}' for c in choices if c != d['right'][0])
                    return {
                        'template': key, 'concept': concept, 'level': level,
                        'title': d['title'], 'prompt': d['prompt'], 'choices': choices, 'answer': choices.index(d['right'][0]),
                        'explanation': f'{d["reason"]} {notes}', 'moral': d['moral'],
                        'steps': d['steps'], 'size': d['size'], 'seed': f'{seed}:{slot["label"]}:{attempt}',
                    }
                reason = 'the same as an earlier puzzle'
            else:
                reason = '; '.join(bad)
        rejected.setdefault(key, {})
        rejected[key][reason] = rejected[key].get(reason, 0) + 1
    raise SystemExit(f'{key} ({slot["label"]}): no puzzle passed the checks in {ATTEMPTS} draws: {rejected.get(key)}')


def main():
    req = json.load(sys.stdin)
    seen, rejected = set(), {}
    puzzles = [make(req['seed'], s, seen, rejected) for s in req['slots']]
    json.dump({'puzzles': puzzles, 'rejected': rejected}, sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()
