"""LimitFables puzzle templates.

Each template draws a few values from a seeded random stream and returns one multiple-choice
puzzle: the right answer, worked out by hand-written rules, and three wrong choices, each the
exact result of a named, common mistake. Every label a player reads is written here in plain
Unicode (x², √, ∫, π), never printed by sympy, so the bank doesn't depend on sympy's printer.

Nothing here is trusted on its own: tools/check.py rebuilds each function from the drawn values
and works out the right answer again with sympy (diff, integrate, limit, summation), then rejects
the draw if the two disagree, if a wrong choice is secretly right, or if two choices coincide.

A template returns a dict:
  title, prompt          what the player reads
  right                  (label, value)       value: a sympy expression or number, or text such
                                              as 'dne' (no limit) or 'diverges'
  reason                 why the right answer is right (the start of the explanation)
  wrongs                 three (label, value, mistake)
  moral                  one line
  params                 the drawn values, which check.py uses to rebuild the problem itself
  steps, size            difficulty inputs: reasoning steps, and how big the expressions are
"""
from fractions import Fraction as F

import sympy as sp

x, C = sp.symbols('x C')
WORDS = {2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}


class Skip(Exception):
    """This draw can't make a clear puzzle; draw again."""


def need(cond, why):
    if not cond:
        raise Skip(why)


SUPS = str.maketrans('0123456789-', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻')


def sup(n):
    return str(n).translate(SUPS)


def R(q):
    """A Fraction or int as an exact sympy number."""
    q = F(q)
    return sp.Rational(q.numerator, q.denominator)


def num(q):
    """3, −3, 3/4 or −3/4, with a true minus sign."""
    q = F(q)
    s = str(abs(q.numerator)) if q.denominator == 1 else f'{abs(q.numerator)}/{q.denominator}'
    return ('−' if q < 0 else '') + s


def xpow(p, var='x'):
    return '' if p == 0 else (var if p == 1 else f'{var}{sup(p)}')


def term(c, p, var='x', first=True):
    """One term of a polynomial, with its sign: 3x², −x, + 5, − 2x."""
    c = F(c)
    a = abs(c)
    body = xpow(p, var)
    if p == 0:
        mag = num(a)
    elif a == 1:
        mag = body
    elif a.denominator == 1:
        mag = f'{a.numerator}{body}'
    else:
        mag = f'{"" if a.numerator == 1 else a.numerator}{body}/{a.denominator}'
    if first:
        return ('−' if c < 0 else '') + mag
    return (' − ' if c < 0 else ' + ') + mag


def poly(terms, var='x'):
    """Terms [(c, p), ...] in the order given, zeros left out: 3x² − 2x + 5."""
    terms = [(F(c), p) for c, p in terms if F(c) != 0]
    if not terms:
        return '0'
    return ''.join(term(c, p, var, i == 0) for i, (c, p) in enumerate(terms))


def pexpr(terms):
    """The same polynomial as a sympy expression."""
    return sum((R(c) * x ** p for c, p in terms), sp.Integer(0))


def lin(a, b, var='x'):
    """ax + b as text."""
    return poly([(a, 1), (b, 0)], var)


def paren(s):
    return s if all(ch not in s for ch in ' +−') else f'({s})'


def k_times(k, s):
    """k·s, written 3cos(2x) or cos(2x) for k = 1 or −cos(2x) for k = −1."""
    k = F(k)
    if k == 1:
        return s
    if k == -1:
        return '−' + s
    return f'{num(k)}{s}'


# ================================================================ limits

def lim_plug(r):
    a = r.randint(-4, 5)
    c = r.randint(-6, 9)
    d = r.randint(1, 6)
    need(a + d != 0, 'the bottom is zero there')
    val = F(a * a + c, a + d)
    top = F(a * a + c)
    need(val not in (F(a), top, F(0)), 'the mistakes coincide')
    return {
        'title': 'A plain limit',
        'prompt': f'What is the limit of ({poly([(1, 2), (c, 0)])})/({lin(1, d)}) as x → {num(a)}?',
        'right': (num(val), R(val)),
        'reason': f'The function is continuous at x = {num(a)}: the bottom is {a + d}, not 0. So just put x = {num(a)} in: {num(top)}/{paren(num(a + d))} = {num(val)}.',
        'wrongs': [
            ('It doesn\'t exist: x never reaches ' + num(a), 'dne', 'a limit asks what the values approach, and here they approach the value at the point.'),
            (num(a), R(a), 'gave the number x approaches, not the value the function approaches.'),
            (num(top), R(top), 'put the number into the top and forgot the bottom.'),
        ],
        'moral': 'Where a function is continuous, the limit is just its value.',
        'params': {'a': a, 'c': c, 'd': d}, 'steps': 1, 'size': 2,
    }


def lim_recip(r):
    c = r.choice([2, 3, 5, 7, 10, 100, 1000])
    p = r.choice([1, 2, 3])
    return {
        'title': 'Far out',
        'prompt': f'What is the limit of {c}/{xpow(p)} as x → ∞?',
        'right': ('0', sp.Integer(0)),
        'reason': (f'As x grows without bound, {c}/x shrinks toward 0, however large {c} is.' if p == 1
                   else f'As x grows without bound, {xpow(p)} does too, so {c} divided by it shrinks toward 0, however large {c} is.'),
        'wrongs': [
            (str(c), sp.Integer(c), f'kept the {c}, but the bottom swamps it.'),
            ('∞', sp.oo, 'the bottom grows, which makes the fraction smaller, not larger.'),
            ('It doesn\'t exist: ∞ isn\'t a number', 'dne', 'x → ∞ is fine for a limit: the values settle down to 0.'),
        ],
        'moral': 'A fixed number divided by something growing without bound goes to 0.',
        'params': {'c': c, 'p': p}, 'steps': 1, 'size': 1,
    }


def lim_factor(r):
    a = r.randint(-5, 6)
    b = r.randint(-5, 6)
    need(a != 0 and a + b != 0 and b != 0 and a + b != a, 'too special')
    top = poly([(1, 2), (b - a, 1), (-a * b, 0)])
    return {
        'title': '0/0',
        'prompt': f'What is the limit of ({top})/({lin(1, -a)}) as x → {num(a)}?',
        'right': (num(a + b), R(a + b)),
        'reason': f'At x = {num(a)} it is 0/0, so simplify first: {top} = ({lin(1, -a)})({lin(1, b)}). For x ≠ {num(a)} the fraction is {lin(1, b)}, which approaches {num(a + b)}.',
        'wrongs': [
            ('It doesn\'t exist (0/0)', 'dne', '0/0 is a signal to simplify, not an answer.'),
            ('0', sp.Integer(0), 'took only the top, which is 0 there.'),
            (num(a), R(a), f'guessed from the {num(a)} in x → {num(a)}.'),
        ],
        'moral': '0/0 means "look closer", not "no limit".',
        'params': {'a': a, 'b': b}, 'steps': 2, 'size': 3,
    }


def lim_sin(r):
    k = r.choice([2, 3, 4, 5, 6, 7, 9])
    fn = r.choice(['sin', 'tan'])
    return {
        'title': 'A famous limit',
        'prompt': f'What is the limit of {fn}({k}x)/x as x → 0?',
        'right': (str(k), sp.Integer(k)),
        'reason': f'Near 0, {fn}(u)/u → 1. Write {fn}({k}x)/x = {k} · {fn}({k}x)/({k}x), and the second factor → 1, so the limit is {k}.',
        'wrongs': [
            ('1', sp.Integer(1), f'used {fn}(u)/u → 1 without matching the {k}x on top with a {k}x below.'),
            ('0', sp.Integer(0), f'took {fn}(0) = 0 on top and forgot the bottom is 0 too.'),
            ('It doesn\'t exist (0/0)', 'dne', '0/0 is a signal to look closer, not an answer.'),
        ],
        'moral': '0/0 hides a real value: find it before giving up.',
        'params': {'k': k, 'fn': fn}, 'steps': 2, 'size': 2,
    }


def lim_infinity(r):
    p, q = r.choice([(2, 2), (2, 2), (3, 3), (2, 3), (1, 2), (3, 2)])
    a = r.choice([1, 2, 3, 4, 5, 6])
    b = r.choice([1, 2, 3, 4, 5, 7])
    c = r.randint(1, 9)
    d = r.randint(1, 9)
    need(F(a, b) != F(c, d) and a != b, 'too special')
    top = poly([(a, p), (c, 0)])
    bot = poly([(b, q), (d, 0)])
    if p == q:
        val, vlabel = R(F(a, b)), num(F(a, b))
        reason = f'For large x only the leading terms matter: {a}{xpow(p)}/({b}{xpow(q)}) = {num(F(a, b))}.'
        wrongs = [
            ('∞', sp.oo, 'both top and bottom grow, but at the same rate, so their ratio settles.'),
            (num(F(c, d)), R(F(c, d)), 'used the constant terms, which matter only near x = 0.'),
            ('1', sp.Integer(1), 'cancelled the powers but forgot the leading numbers.'),
        ]
    elif p < q:
        val, vlabel = sp.Integer(0), '0'
        reason = f'The bottom has the higher power, {xpow(q)}, so it outgrows the top and the fraction goes to 0.'
        wrongs = [
            (num(F(a, b)), R(F(a, b)), 'divided the leading numbers but ignored the different powers.'),
            ('∞', sp.oo, 'both grow, but the bottom grows faster.'),
            (num(F(c, d)), R(F(c, d)), 'used the constant terms, which matter only near x = 0.'),
        ]
    else:
        val, vlabel = sp.oo, '∞'
        reason = f'The top has the higher power, {xpow(p)}, so it outgrows the bottom and the fraction grows without bound.'
        wrongs = [
            (num(F(a, b)), R(F(a, b)), 'divided the leading numbers but ignored the different powers.'),
            ('0', sp.Integer(0), 'it is the bottom that falls behind here, not the top.'),
            (num(F(c, d)), R(F(c, d)), 'used the constant terms, which matter only near x = 0.'),
        ]
    return {
        'title': 'Who wins?',
        'prompt': f'What is the limit of ({top})/({bot}) as x → ∞?',
        'right': (vlabel, val), 'reason': reason, 'wrongs': wrongs,
        'moral': 'As x → ∞, the highest powers decide.',
        'params': {'a': a, 'b': b, 'c': c, 'd': d, 'p': p, 'q': q}, 'steps': 2, 'size': 3,
    }


def lim_jump(r):
    a = r.randint(-4, 5)
    kind = r.choice(['abs', 'recip'])
    if kind == 'abs':
        prompt = f'What is the limit of |{lin(1, -a)}|/({lin(1, -a)}) as x → {num(a)}?'
        reason = f'From the right, {lin(1, -a)} is positive and the fraction is 1; from the left it is negative and the fraction is −1. The two sides disagree, so there is no limit.'
        wrongs = [
            ('1', sp.Integer(1), 'looked only from the right.'),
            ('−1', sp.Integer(-1), 'looked only from the left.'),
            ('0', sp.Integer(0), 'averaged the two sides, but a limit needs them to agree.'),
        ]
    else:
        prompt = f'What is the limit of 1/({lin(1, -a)}) as x → {num(a)}?'
        reason = f'Just right of {num(a)} the fraction is huge and positive; just left it is huge and negative. The two sides go opposite ways, so there is no limit.'
        wrongs = [
            ('∞', sp.oo, 'looked only from the right.'),
            ('−∞', -sp.oo, 'looked only from the left.'),
            ('0', sp.Integer(0), 'a fraction with a shrinking bottom grows, it doesn\'t shrink.'),
        ]
    return {
        'title': 'Left and right',
        'prompt': prompt,
        'right': ('It doesn\'t exist: the two sides disagree', 'dne'),
        'reason': reason, 'wrongs': wrongs,
        'moral': 'A limit exists only when the left and right sides agree.',
        'params': {'a': a, 'kind': kind}, 'steps': 2, 'size': 2,
    }


# ================================================================ derivatives

def der_power(r):
    n = r.randint(2, 9)
    c = r.choice([1, 1, 2, 3, 4, 5, 6])
    f = term(c, n)
    return {
        'title': 'The power rule',
        'prompt': f'What is the derivative of {f}?',
        'right': (term(c * n, n - 1), c * n * x ** (n - 1)),
        'reason': f'Power rule: bring the {n} down and lower the power by one: {c} · {n}{xpow(n - 1) or ""} = {term(c * n, n - 1)}.' if c != 1 else f'Power rule: bring the {n} down and lower the power by one.',
        'wrongs': [
            (term(c, n - 1), c * x ** (n - 1), f'lowered the power but dropped the {n}.'),
            (term(c * n, n), c * n * x ** n, f'brought the {n} down but kept the power.'),
            (term(F(c, n + 1), n + 1), R(F(c, n + 1)) * x ** (n + 1), 'integrated instead of differentiating.'),
        ],
        'moral': 'Power rule: d/dx xⁿ = n·xⁿ⁻¹.',
        'params': {'c': c, 'n': n}, 'steps': 1, 'size': 1,
    }


def der_poly(r):
    a = r.choice([2, 3, 4, 5, -2, -3])
    b = r.choice([1, 2, 3, 4, 5, 6, 7, -1, -2, -3, -5])
    c = r.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, -4, -7])
    f = poly([(a, 2), (b, 1), (c, 0)])
    return {
        'title': 'Term by term',
        'prompt': f'What is the derivative of {f}?',
        'right': (poly([(2 * a, 1), (b, 0)]), 2 * a * x + b),
        'reason': f'Differentiate term by term: {term(a, 2)} gives {term(2 * a, 1)}, {term(b, 1)} gives {num(b)}, and the constant {num(c)} gives 0.',
        'wrongs': [
            (poly([(2 * a, 1), (b, 0)]) + term(c, 0, first=False), 2 * a * x + b + c, f'kept the constant {num(c)}, whose derivative is 0.'),
            (poly([(a, 1), (b, 0)]), a * x + b, f'lowered the power of {term(a, 2)} but dropped the 2.'),
            (poly([(2 * a, 1)]), 2 * a * x, f'dropped the {num(b)} from {term(b, 1)}, whose derivative is {num(b)}.'),
        ],
        'moral': 'Constants vanish; every x term leaves its coefficient.',
        'params': {'a': a, 'b': b, 'c': c}, 'steps': 1, 'size': 3,
    }


def der_chain_trig(r):
    k = r.choice([2, 3, 4, 5, 6, 7])
    fn = r.choice(['sin', 'cos'])
    if fn == 'sin':
        right, rv = f'{k}cos({k}x)', k * sp.cos(k * x)
        reason = f'Chain rule: the derivative of the outside, cos({k}x), times the derivative of the inside, {k}.'
        wrongs = [
            (f'cos({k}x)', sp.cos(k * x), f'forgot the chain rule\'s factor of {k}.'),
            (f'{k}cos(x)', k * sp.cos(x), f'changed the inside to x.'),
            (f'−{k}cos({k}x)', -k * sp.cos(k * x), 'gave sin\'s derivative a minus sign, which belongs to cos.'),
        ]
    else:
        right, rv = f'−{k}sin({k}x)', -k * sp.sin(k * x)
        reason = f'Chain rule: the derivative of the outside, −sin({k}x), times the derivative of the inside, {k}.'
        wrongs = [
            (f'−sin({k}x)', -sp.sin(k * x), f'forgot the chain rule\'s factor of {k}.'),
            (f'{k}sin({k}x)', k * sp.sin(k * x), 'lost the minus sign: the derivative of cos is −sin.'),
            (f'−{k}sin(x)', -k * sp.sin(x), 'changed the inside to x.'),
        ]
    return {
        'title': 'The chain rule',
        'prompt': f'What is the derivative of {fn}({k}x)?',
        'right': (right, rv), 'reason': reason, 'wrongs': wrongs,
        'moral': 'Chain rule: multiply by the derivative of the inside.',
        'params': {'k': k, 'fn': fn}, 'steps': 2, 'size': 1,
    }


def der_exp(r):
    k = r.choice([2, 3, 4, 5, 6, 7, 8, 9, -2, -3, -4, -5])
    ks = num(k)
    return {
        'title': 'The chain rule',
        'prompt': f'What is the derivative of e^({ks}x)?',
        'right': (k_times(k, f'e^({ks}x)'), k * sp.exp(k * x)),
        'reason': f'eᵘ is its own derivative, and the chain rule multiplies by the derivative of the inside, {ks}.',
        'wrongs': [
            (f'e^({ks}x)', sp.exp(k * x), f'forgot the chain rule\'s factor of {ks}.'),
            (f'{ks}x·e^({ks}x − 1)', k * x * sp.exp(k * x - 1), 'used the power rule, which is for xⁿ, not for eᵘ.'),
            (k_times(k, 'eˣ'), k * sp.exp(x), 'changed the inside to x.'),
        ],
        'moral': 'eᵘ keeps its shape; the chain rule adds the inside\'s derivative.',
        'params': {'k': k}, 'steps': 2, 'size': 1,
    }


def der_ln(r):
    k = r.choice([2, 3, 4, 5, 6, 7, 8, 9, 10, 12])
    return {
        'title': 'The chain rule',
        'prompt': f'What is the derivative of ln({k}x), for x > 0?',
        'right': ('1/x', 1 / x),
        'reason': f'Chain rule: 1/({k}x) times the inside\'s derivative, {k}, is {k}/({k}x) = 1/x. (Or: ln({k}x) = ln {k} + ln x, and ln {k} is a constant.)',
        'wrongs': [
            (f'{k}/x', sp.Integer(k) / x, f'multiplied by {k} but forgot the {k} in the bottom.'),
            (f'1/({k}x)', 1 / (k * x), f'forgot the chain rule\'s factor of {k}.'),
            (f'1/{k}', sp.Rational(1, k), f'differentiated only the {k}x inside.'),
        ],
        'moral': 'ln(kx) and ln x differ by a constant, so they share a derivative.',
        'params': {'k': k}, 'steps': 2, 'size': 1,
    }


def der_product(r):
    kind = r.choice(['exp', 'exp', 'sin', 'cos'])
    n = r.choice([1, 2, 3])
    xn = xpow(n)
    dxn = term(n, n - 1)
    if kind == 'exp':
        g, dg, gv, dgv = 'eˣ', 'eˣ', sp.exp(x), sp.exp(x)
    elif kind == 'sin':
        g, dg, gv, dgv = 'sin x', 'cos x', sp.sin(x), sp.cos(x)
    else:
        g, dg, gv, dgv = 'cos x', '(−sin x)', sp.cos(x), -sp.sin(x)
    f = f'{xn}·{g}'
    dfn = n * x ** (n - 1)
    first = f'{dg}' if n == 1 else f'{dxn}·{g}'
    second = f'{xn}·{dg}'
    right_label = f'{first if n > 1 else g} + {second}' if kind != 'cos' else f'{first if n > 1 else g} − {xn}·sin x'
    return {
        'title': 'The product rule',
        'prompt': f'What is the derivative of {f}?',
        'right': (right_label, dfn * gv + x ** n * dgv),
        'reason': f'Product rule: (first)′·second + first·(second)′ = {dxn}·{g} + {xn}·{dg}.',
        'wrongs': [
            ((f'−{dxn}·sin x' if kind == 'cos' else f'{dxn}·{dg}') if n > 1 else dg.strip('()'), dfn * dgv, f'multiplied the two derivatives ({dxn} and {dg.strip("()")}).'),
            (f'−{xn}·sin x' if kind == 'cos' else f'{xn}·{dg}', x ** n * dgv, f'differentiated only the {g}.'),
            (f'{dxn}·{g}' if n > 1 else g, dfn * gv, f'differentiated only the {xn}.') if kind != 'exp'
            else (f'{xn}·eˣ⁻¹', x ** n * sp.exp(x - 1), 'used the power rule on eˣ.'),
        ],
        'moral': 'The derivative of a product is not the product of derivatives.',
        'params': {'kind': kind, 'n': n}, 'steps': 2, 'size': 2,
    }


def der_chain_power(r):
    a = r.choice([2, 3, 4, 5])
    b = r.choice([1, 2, 3, -1, -2, -5])
    n = r.choice([3, 4, 5, 6, 7])
    inside = lin(a, b)
    u = a * x + b
    return {
        'title': 'Power of an inside',
        'prompt': f'What is the derivative of ({inside}){sup(n)}?',
        'right': (f'{n * a}({inside}){sup(n - 1)}', n * a * u ** (n - 1)),
        'reason': f'Chain rule: {n}({inside}){sup(n - 1)} times the derivative of the inside, {a}, gives {n * a}({inside}){sup(n - 1)}.',
        'wrongs': [
            (f'{n}({inside}){sup(n - 1)}', n * u ** (n - 1), f'forgot to multiply by the inside\'s derivative, {a}.'),
            (f'{n * a}({inside}){sup(n)}', n * a * u ** n, 'brought the power down but kept it.'),
            (f'{n}({inside}){sup(n - 1)} + {a}', n * u ** (n - 1) + a, f'added the inside\'s derivative, {a}, instead of multiplying by it.'),
        ],
        'moral': 'Chain rule: the outside\'s derivative, then times the inside\'s.',
        'params': {'a': a, 'b': b, 'n': n}, 'steps': 2, 'size': 2,
    }


def der_quotient(r):
    c = r.choice([1, 2, 3, 4, 5, 6, 7, -1, -2, -3, -4, -5])
    bot = lin(1, c)
    return {
        'title': 'The quotient rule',
        'prompt': f'What is the derivative of x/({bot})?',
        'right': (f'{num(c)}/({bot})²', sp.Integer(c) / (x + c) ** 2),
        'reason': f'Quotient rule: (bottom · top′ − top · bottom′)/bottom² = (({bot}) · 1 − x · 1)/({bot})² = {num(c)}/({bot})².',
        'wrongs': [
            ('1', sp.Integer(1), 'divided the derivative of the top by the derivative of the bottom, 1/1.'),
            (f'{num(-c)}/({bot})²', sp.Integer(-c) / (x + c) ** 2, 'subtracted in the wrong order: the bottom times the top\'s derivative comes first.'),
            (f'1/({bot})', 1 / (x + c), 'differentiated only the top.'),
        ],
        'moral': 'A quotient\'s derivative is not the quotient of derivatives.',
        'params': {'c': c}, 'steps': 3, 'size': 2,
    }


# ================================================================ integrals

def int_plus_c(r):
    n = r.randint(1, 5)
    m = r.choice([1, 2, 3])
    c = m * (n + 1)
    f = term(c, n)
    anti = term(m, n + 1)
    return {
        'title': 'Antiderivative',
        'prompt': f'What is ∫ {f} dx?',
        'right': (f'{anti} + C', m * x ** (n + 1) + C),
        'reason': f'{anti} has derivative {f}; any constant could be added, so + C.',
        'wrongs': [
            (anti, m * x ** (n + 1), 'forgot the constant of integration.'),
            (term(c * n, n - 1) if n > 1 else str(c), c * n * x ** (n - 1), 'differentiated instead of integrating.'),
            (f'{term(c, n + 1)} + C', c * x ** (n + 1) + C, f'raised the power but forgot to divide by the new power, {n + 1}.'),
        ],
        'moral': 'Every antiderivative carries a + C.',
        'params': {'c': c, 'n': n}, 'steps': 1, 'size': 1,
    }


def int_triangle(r):
    k = r.choice([1, 1, 2, 3, 4])
    b = r.choice([2, 3, 4, 5, 6])
    area = F(k * b * b, 2)
    return {
        'title': 'Area under a line',
        'prompt': f'What is the area under y = {term(k, 1)} from x = 0 to x = {b}?',
        'right': (num(area), R(area)),
        'reason': f'It\'s a triangle with base {b} and height {k * b}: ½ · {b} · {k * b} = {num(area)}. The integral of {term(k, 1)} from 0 to {b} agrees.',
        'wrongs': [
            (str(k * b * b), sp.Integer(k * b * b), 'forgot the ½ for a triangle.'),
            (str(k * b), sp.Integer(k * b), f'gave the height at x = {b}, not the area.'),
            (term(F(k, 2), 2), R(F(k, 2)) * x ** 2, 'an area is a number, not a function: put in the bounds.'),
        ],
        'moral': 'A definite integral gives a number: check it with a shape.',
        'params': {'k': k, 'b': b}, 'steps': 1, 'size': 1,
    }


def over_power(q, m, sign='−'):
    """q/xᵐ with a sign, as text: −1/x, −2/x², −1/(2x²)."""
    q = F(q)
    if q.denominator == 1:
        return f'{sign}{q.numerator}/{xpow(m)}'
    return f'{sign}{"" if q.numerator == 1 else q.numerator}/({q.denominator}{xpow(m)})'.replace('/(', '1/(', 1) if q.numerator == 1 else f'{sign}{q.numerator}/({q.denominator}{xpow(m)})'


def int_negative_power(r):
    n = r.choice([2, 3, 4])
    c = r.choice([1, 1, 2, 3, 6])
    m = n - 1
    right = over_power(F(c, m), m) + ' + C'
    return {
        'title': 'A negative power',
        'prompt': f'What is ∫ {c}/{xpow(n)} dx?',
        'right': (right, -R(F(c, m)) / x ** m + C),
        'reason': f'Write it as {"" if c == 1 else c}x{sup(-n)} and reverse the power rule: raise the power to {sup(-m) and -m}, then divide by {-m}: {right}.'.replace(f'to {-m},', f'to −{m},').replace(f'by {-m}:', f'by −{m}:'),
        'wrongs': [
            (f'{"" if c == 1 else c}ln({xpow(n)}) + C', c * sp.log(x ** n) + C, 'used ln for every 1/something; ln is only for 1/x.'),
            (over_power(F(c, n + 1), n + 1) + ' + C', -R(F(c, n + 1)) / x ** (n + 1) + C, f'moved the power the wrong way: −{n} + 1 is −{m}, not −{n + 1}.'),
            (f'−{c * n}/{xpow(n + 1)} + C', -sp.Integer(c * n) / x ** (n + 1) + C, 'differentiated instead of integrating.'),
        ],
        'moral': 'Reverse the power rule: raise the power, then divide by the new power.',
        'params': {'c': c, 'n': n}, 'steps': 2, 'size': 1,
    }


def int_bounds(r):
    k = r.choice([1, 2, 3, 4])
    a = r.randint(1, 4)
    b = r.randint(a + 1, 7)
    val = F(k * (b * b - a * a), 2)
    return {
        'title': 'Mind the bounds',
        'prompt': f'What is ∫ from {a} to {b} of {term(k, 1)} dx?',
        'right': (num(val), R(val)),
        'reason': f'An antiderivative is {term(F(k, 2), 2)}. Evaluate at the top bound minus at the bottom: {num(F(k * b * b, 2))} − {num(F(k * a * a, 2))} = {num(val)}.',
        'wrongs': [
            (num(F(k * b * b, 2)), R(F(k * b * b, 2)), f'evaluated at the top bound only; the bottom bound, {a}, counts too.'),
            (num(F(k * (b - a) ** 2, 2)), R(F(k * (b - a) ** 2, 2)), 'subtracted the bounds first and squared the difference.'),
            (num(k * (b * b - a * a)), sp.Integer(k * (b * b - a * a)), 'forgot to divide by 2 when reversing the power rule.'),
        ],
        'moral': 'A definite integral is F(top) − F(bottom).',
        'params': {'k': k, 'a': a, 'b': b}, 'steps': 2, 'size': 2,
    }


def int_reverse_trig(r):
    k = r.choice([2, 3, 4, 5, 6])
    fn = r.choice(['cos', 'sin'])
    if fn == 'cos':
        right, rv = f'sin({k}x)/{k} + C', sp.sin(k * x) / k + C
        wrongs = [
            (f'sin({k}x) + C', sp.sin(k * x) + C, f'forgot to divide by {k}: sin({k}x) has derivative {k}cos({k}x).'),
            (f'{k}sin({k}x) + C', k * sp.sin(k * x) + C, f'multiplied by {k} as in the chain rule; integrating divides.'),
            (f'−sin({k}x)/{k} + C', -sp.sin(k * x) / k + C, 'added a minus sign; the antiderivative of cos is +sin.'),
        ]
        reason = f'sin({k}x) has derivative {k}cos({k}x), so divide by {k}: sin({k}x)/{k} + C.'
    else:
        right, rv = f'−cos({k}x)/{k} + C', -sp.cos(k * x) / k + C
        wrongs = [
            (f'−cos({k}x) + C', -sp.cos(k * x) + C, f'forgot to divide by {k}.'),
            (f'cos({k}x)/{k} + C', sp.cos(k * x) / k + C, 'lost the minus sign: the antiderivative of sin is −cos.'),
            (f'−{k}cos({k}x) + C', -k * sp.cos(k * x) + C, f'multiplied by {k} as in the chain rule; integrating divides.'),
        ]
        reason = f'−cos({k}x) has derivative {k}sin({k}x), so divide by {k}: −cos({k}x)/{k} + C.'
    return {
        'title': 'Undo the chain rule',
        'prompt': f'What is ∫ {fn}({k}x) dx?',
        'right': (right, rv), 'reason': reason, 'wrongs': wrongs,
        'moral': 'Check an antiderivative by differentiating it.',
        'params': {'k': k, 'fn': fn}, 'steps': 2, 'size': 1,
    }


def int_reverse_exp(r):
    k = r.choice([2, 3, 4, 5, 6, 7, 8, 9, -2, -3, -4, -5])
    ks = num(k)
    return {
        'title': 'Undo the chain rule',
        'prompt': f'What is ∫ e^({ks}x) dx?',
        'right': (f'e^({ks}x)/{ks} + C' if k > 0 else f'−e^({ks}x)/{-k} + C', sp.exp(k * x) / k + C),
        'reason': f'e^({ks}x) has derivative {ks}·e^({ks}x), so divide by {ks}.',
        'wrongs': [
            (f'e^({ks}x) + C', sp.exp(k * x) + C, f'forgot to divide by {ks}.'),
            (f'{k_times(k, f"e^({ks}x)")} + C', k * sp.exp(k * x) + C, f'multiplied by {ks} as in the chain rule; integrating divides.'),
            (f'e^({ks}x + 1)/({ks}x + 1) + C', sp.exp(k * x + 1) / (k * x + 1) + C, 'used the power rule, which is for xⁿ, not for eᵘ.'),
        ],
        'moral': 'Check an antiderivative by differentiating it.',
        'params': {'k': k}, 'steps': 2, 'size': 1,
    }


def int_signed(r):
    a = r.randint(1, 5)
    b = r.randint(1, 6)
    need(a != b, 'symmetric')
    val = F(b * b - a * a, 2)
    return {
        'title': 'Below the axis',
        'prompt': f'What is ∫ from −{a} to {b} of x dx?',
        'right': (num(val), R(val)),
        'reason': f'x²/2 at {b} minus at −{a}: {num(F(b * b, 2))} − {num(F(a * a, 2))} = {num(val)}. The part below the axis, from −{a} to 0, counts as negative.',
        'wrongs': [
            (num(F(b * b + a * a, 2)), R(F(b * b + a * a, 2)), 'counted the part below the axis as positive area; the integral subtracts it.'),
            (num(F((a + b) ** 2, 2)), R(F((a + b) ** 2, 2)), 'treated it as one triangle across the whole interval.'),
            (num(b * b - a * a), sp.Integer(b * b - a * a), 'forgot to divide by 2.'),
        ],
        'moral': 'An integral counts area below the axis as negative.',
        'params': {'a': a, 'b': b}, 'steps': 3, 'size': 2,
    }


# ================================================================ applications

def app_tangent(r):
    a = r.randint(-3, 4)
    b = r.randint(-5, 6)
    c = r.randint(-5, 9)
    f = poly([(1, 2), (b, 1), (c, 0)])
    slope = 2 * a + b
    val = a * a + b * a + c
    need(len({slope, val, 2 * a, a * a}) == 4, 'the mistakes coincide')
    return {
        'title': 'Slope of a curve',
        'prompt': f'What is the slope of the tangent line to y = {f} at x = {num(a)}?',
        'right': (num(slope), sp.Integer(slope)),
        'reason': f'The slope is the derivative, {poly([(2, 1), (b, 0)])}, at x = {num(a)}: {num(slope)}.',
        'wrongs': [
            (num(val), sp.Integer(val), 'gave the height of the curve there, y, not its slope.'),
            (num(2 * a), sp.Integer(2 * a), f'differentiated x² but dropped the {term(b, 1)} term.' if b else 'dropped a term.'),
            (num(a * a), sp.Integer(a * a), 'put x into x² instead of differentiating.'),
        ],
        'moral': 'The slope of a curve at a point is its derivative there.',
        'params': {'a': a, 'b': b, 'c': c}, 'steps': 1, 'size': 3,
    }


def app_velocity(r):
    a = r.choice([1, 2, 3, 4, 5])
    b = r.choice([1, 2, 3, 4, 6, 8, 10])
    T = r.randint(2, 6)
    s = poly([(a, 2), (b, 1)], 't')
    v = 2 * a * T + b
    pos = a * T * T + b * T
    avg = a * T + b
    need(len({v, pos, avg, 2 * a}) == 4, 'the mistakes coincide')
    return {
        'title': 'How fast?',
        'prompt': f'A cart\'s position, in meters, is s(t) = {s} after t seconds. How fast is it moving at t = {T}?',
        'right': (f'{v} m/s', sp.Integer(v)),
        'reason': f'Velocity is the derivative of position: s′(t) = {poly([(2 * a, 1), (b, 0)], "t")}, and at t = {T} that is {v} m/s.',
        'wrongs': [
            (f'{pos} m/s', sp.Integer(pos), f'that\'s its position at t = {T}, in meters.'),
            (f'{avg} m/s', sp.Integer(avg), f'that\'s its average speed over the first {T} seconds; it is speeding up.'),
            (f'{2 * a} m/s', sp.Integer(2 * a), 'that\'s its acceleration, the second derivative.'),
        ],
        'moral': 'Velocity is the rate of change of position.',
        'params': {'a': a, 'b': b, 'T': T}, 'steps': 1, 'size': 2,
    }


def app_area_between(r):
    k = r.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    val = F(k ** 3, 6)
    return {
        'title': 'Between two curves',
        'prompt': f'What is the area between y = {term(k, 1)} and y = x², from where they cross at x = 0 to where they cross again?',
        'right': (num(val), R(val)),
        'reason': f'They cross at x = 0 and x = {k}. On that stretch {term(k, 1)} is on top, so the area is ∫ from 0 to {k} of ({term(k, 1)} − x²) dx = {num(F(k ** 3, 2))} − {num(F(k ** 3, 3))} = {num(val)}.',
        'wrongs': [
            (num(F(k ** 3, 2)), R(F(k ** 3, 2)), f'found the area under {term(k, 1)} alone, without taking away the part under x².'),
            (num(F(k ** 3, 3)), R(F(k ** 3, 3)), 'found the area under x² alone.'),
            (num(-val), -R(val), 'subtracted the wrong way round; an area is never negative.'),
        ],
        'moral': 'Area between curves: top minus bottom, between the crossings.',
        'params': {'k': k}, 'steps': 3, 'size': 2,
    }


def app_max_product(r):
    S = r.choice([6, 8, 10, 12, 14, 16, 18, 20, 24, 30])
    h = S // 2
    best = h * h
    return {
        'title': 'The biggest product',
        'prompt': f'Two numbers add up to {S}. What is the largest their product can be?',
        'right': (str(best), sp.Integer(best)),
        'reason': f'The product x({S} − x) has derivative {S} − 2x = 0 at x = {h}, giving {h} · {h} = {best}.',
        'wrongs': [
            (str((h - 1) * (h + 1)), sp.Integer((h - 1) * (h + 1)), f'tried {h - 1} and {h + 1}, but the two halves, {h} and {h}, do better.'),
            (str(S - 1), sp.Integer(S - 1), f'used 1 and {S - 1}.'),
            (str(S * S), sp.Integer(S * S), 'squared the total.'),
        ],
        'moral': 'At a smooth maximum the slope is zero.',
        'params': {'S': S}, 'steps': 2, 'size': 2,
    }


def app_wall(r):
    P = r.choice([8, 12, 16, 20, 24, 40, 60, 80, 100])
    best = F(P * P, 8)
    eq3 = F(P, 3) ** 2
    sq = F(P, 4) ** 2
    return {
        'title': 'Fence against a wall',
        'prompt': f'You have {P} m of fence to make a rectangle against a long wall, so only three sides need fence. What is the largest area you can enclose?',
        'right': (f'{num(best)} m²', R(best)),
        'reason': f'With two sides of x and one of {P} − 2x, the area x({P} − 2x) has derivative {P} − 4x = 0 at x = {num(F(P, 4))}. Then the long side is {num(F(P, 2))} and the area {num(best)} m².',
        'wrongs': [
            (f'{num(eq3)} m²', R(eq3), 'made all three fenced sides equal, but the side along the wall should be twice as long.'),
            (f'{num(sq)} m²', R(sq), 'made a square from all the fence, forgetting the wall saves a side.'),
            (f'{num(F(P, 4))} m²', R(F(P, 4)), f'that\'s the best width, x = {num(F(P, 4))} m, not the area.'),
        ],
        'moral': 'Write the area in one variable, then set its derivative to zero.',
        'params': {'P': P}, 'steps': 3, 'size': 2,
    }


def app_rates(r):
    R0 = r.choice([2, 3, 4, 5, 6, 8, 10])
    rate = r.choice([1, 2, 3, 4, 5])
    v = 2 * R0 * rate
    return {
        'title': 'A growing ripple',
        'prompt': f'A circular ripple\'s radius grows at {rate} cm/s. How fast is its area growing when the radius is {R0} cm?',
        'right': (f'{v}π cm²/s', v * sp.pi),
        'reason': f'A = πr², so dA/dt = 2πr · dr/dt = 2π · {R0} · {rate} = {v}π cm²/s.',
        'wrongs': [
            (f'{2 * R0}π cm²/s', 2 * R0 * sp.pi, f'forgot to multiply by the rate the radius grows, {rate} cm/s.'),
            (f'{R0 * R0 * rate}π cm²/s', R0 * R0 * rate * sp.pi, 'multiplied the area by the rate instead of differentiating.'),
            (f'{rate * rate}π cm²/s', rate * rate * sp.pi, 'squared the rate instead of the radius.'),
        ],
        'moral': 'Related rates: differentiate the formula with respect to time.',
        'params': {'R': R0, 'rate': rate}, 'steps': 3, 'size': 2,
    }


# ================================================================ series

def ser_geometric(r):
    a = r.choice([1, 2, 3, 4, 5, 6, 8, 10])
    rr = r.choice([F(1, 2), F(1, 3), F(1, 4), F(2, 3), F(1, 5), F(3, 4)])
    val = F(a) / (1 - rr)
    t2, t3 = F(a) * rr, F(a) * rr * rr
    return {
        'title': 'An endless sum',
        'prompt': f'What is {num(a)} + {num(t2)} + {num(t3)} + …, where each term is {num(rr)} of the one before?',
        'right': (num(val), R(val)),
        'reason': f'A geometric series with first term {a} and ratio {num(rr)}, which is less than 1, sums to {a}/(1 − {num(rr)}) = {num(val)}.',
        'wrongs': [
            ('∞: it never stops', sp.oo, 'infinitely many terms can add up to a finite number when they shrink fast enough.'),
            (num(F(a) / (1 + rr)), R(F(a) / (1 + rr)), 'used 1 + r instead of 1 − r.'),
            (num(F(a) * rr / (1 - rr)), R(F(a) * rr / (1 - rr)), 'started the sum at the second term.'),
        ],
        'moral': 'A geometric series with |r| < 1 sums to a/(1 − r).',
        'params': {'a': a, 'r': [rr.numerator, rr.denominator]}, 'steps': 1, 'size': 2,
    }


def ser_partial(r):
    base = r.choice([2, 3])
    n = r.randint(4, 8)
    last = base ** (n - 1)
    val = (base ** n - 1) // (base - 1)
    terms = ' + '.join(str(base ** i) for i in range(3)) + f' + … + {last}'
    return {
        'title': 'A finite sum',
        'prompt': f'What is {terms}? (Each term is {base} times the one before; there are {n} terms.)',
        'right': (str(val), sp.Integer(val)),
        'reason': f'A finite geometric sum: (rⁿ − 1)/(r − 1) = ({base}{sup(n)} − 1)/{base - 1} = {val}.',
        'wrongs': [
            (num(F(base ** n, base - 1)), R(F(base ** n, base - 1)), 'forgot the − 1 in rⁿ − 1.'),
            (str(last), sp.Integer(last), 'gave the last term, not the sum.'),
            (str((base ** (n + 1) - 1) // (base - 1)), sp.Integer((base ** (n + 1) - 1) // (base - 1)), f'counted {n + 1} terms instead of {n}.'),
        ],
        'moral': 'Count the terms carefully: geometric sums are easy to be off by one.',
        'params': {'base': base, 'n': n}, 'steps': 1, 'size': 2,
    }


def ser_diverge(r):
    a = r.choice([1, 2, 3, 5])
    rr = r.choice([2, 3, F(3, 2), F(5, 4), -2])
    t2, t3, t4 = F(a) * rr, F(a) * F(rr) ** 2, F(a) * F(rr) ** 3
    formula = F(a) / (1 - F(rr))
    shown = num(a) + ''.join(f' − {num(-q)}' if q < 0 else f' + {num(q)}' for q in (t2, t3)) + (' − …' if t4 < 0 else ' + …')
    return {
        'title': 'Does it add up?',
        'prompt': f'What is {shown}, where each term is {num(rr)} times the one before?',
        'right': ('It diverges: there is no sum', 'diverges'),
        'reason': f'The ratio {num(rr)} has size at least 1, so the terms don\'t shrink to 0 and the partial sums never settle. The formula a/(1 − r) holds only for |r| < 1.',
        'wrongs': [
            (num(formula), R(formula), f'used a/(1 − r) outside its range: it needs |r| < 1.'),
            (num(F(a) / (1 + F(rr))) if 1 + F(rr) != 0 else '0', R(F(a) / (1 + F(rr))) if 1 + F(rr) != 0 else sp.Integer(0), 'used 1 + r, and the formula doesn\'t apply anyway.'),
            (num(a), sp.Integer(a), 'kept only the first term.'),
        ],
        'moral': 'Check that the terms shrink before you sum a series.',
        'params': {'a': a, 'r': [F(rr).numerator, F(rr).denominator]}, 'steps': 2, 'size': 2,
    }


def ser_repeating(r):
    kind = r.choice(['one', 'one', 'two'])
    if kind == 'one':
        d = r.randint(1, 9)
        shown = f'0.{str(d) * 6}…'
        val = F(d, 9)
        wrongs = [
            (num(F(d, 10)), R(F(d, 10)), 'kept only the first digit.'),
            (num(F(d * 11, 100)), R(F(d * 11, 100)), 'kept only the first two digits.'),
            (f'Just under {num(val)}, never equal' if d != 9 else 'Just under 1, never equal', 'under', 'an endless decimal is exactly the sum of its series: there is no gap left.'),
        ]
        reason = f'{shown} = {d}/10 + {d}/100 + …, a geometric series with first term {d}/10 and ratio 1/10: ({d}/10)/(1 − 1/10) = {d}/9{"" if val.denominator == 9 else f" = {num(val)}"}.'
    else:
        ab = r.randint(10, 98)
        need(ab % 11 != 0, 'looks like one repeating digit')
        shown = f'0.{str(ab) * 4}…'
        val = F(ab, 99)
        wrongs = [
            (num(F(ab, 100)), R(F(ab, 100)), 'kept only the first two digits.'),
            (num(F(ab, 90)), R(F(ab, 90)), 'divided by 90 instead of 99.'),
            (f'Just under {num(val)}, never equal', 'under', 'an endless decimal is exactly the sum of its series: there is no gap left.'),
        ]
        reason = f'{shown} = {ab}/100 + {ab}/10000 + …, a geometric series with ratio 1/100: ({ab}/100)/(1 − 1/100) = {ab}/99{"" if val.denominator == 99 else f" = {num(val)}"}.'
    return {
        'title': 'An endless decimal',
        'prompt': f'Which fraction equals {shown}, with the pattern repeating forever?',
        'right': (num(val), R(val)), 'reason': reason, 'wrongs': wrongs,
        'moral': 'A repeating decimal is a geometric series, and its sum is exact.',
        'params': {'kind': kind, 'n': d if kind == 'one' else ab}, 'steps': 2, 'size': 2,
    }


def ser_harmonic(r):
    kind = r.choice(['scaled', 'scaled', 'scaled', 'odd'])
    if kind == 'odd':
        m, s = 1, 1
        shown = '1 + 1/3 + 1/5 + 1/7 + …'
        first = F(1)
        squares = ('π²/8', sp.pi ** 2 / 8, 'that\'s the sum of the odd squares, 1 + 1/9 + 1/25 + …, which do shrink fast enough.')
        reason = 'Each term is more than half of the matching term of 1/2 + 1/4 + 1/6 + …, which is half of 1 + 1/2 + 1/3 + …, and that passes any number you name. Terms going to 0 is needed for a sum, but not enough.'
    else:
        m = r.choice([1, 1, 2, 3, 4, 5])
        s = r.choice([1, 1, 2, 3])
        shown = ' + '.join(num(F(1, m * k)) for k in range(s, s + 4)) + ' + …'
        first = F(1, m * s)
        if s == 1:
            lab = {1: 'π²/6', 2: 'π²/12', 3: 'π²/18', 4: 'π²/24', 5: 'π²/30'}[m]
            squares = (lab, sp.pi ** 2 / (6 * m), f'that\'s {"" if m == 1 else num(F(1, m)) + " of "}the sum of the squares, 1 + 1/4 + 1/9 + …, which do shrink fast enough.')
        else:
            squares = (num(first), R(first), 'gave the first term, as if the rest added nothing.')
        reason = f'This is {"" if m == 1 else num(F(1, m)) + " of "}1 + 1/2 + 1/3 + …{"" if s == 1 else " with the first terms left out"}. The terms shrink to 0, but too slowly: the sum passes any number you name. Terms going to 0 is needed for a sum, but not enough.'
    return {
        'title': 'Shrinking terms',
        'prompt': f'What is {shown}, going on forever?',
        'right': ('It diverges: there is no sum', 'diverges'),
        'reason': reason,
        'wrongs': [
            (num(2 * first), R(2 * first), 'treated it like a geometric series that halves each time, but these terms shrink much more slowly.'),
            squares,
            ('It converges, since the terms go to 0', 'converges', 'terms going to 0 is needed, not enough.'),
        ],
        'moral': 'Terms that shrink to 0 can still add up to infinity.',
        'params': {'kind': kind, 'm': m, 's': s}, 'steps': 2, 'size': 2,
    }


def ser_start(r):
    rr = r.choice([F(1, 2), F(1, 3), F(1, 4), F(2, 3), F(1, 5)])
    k = r.randint(2, 4)
    first = rr ** k
    val = first / (1 - rr)
    return {
        'title': 'Where does it start?',
        'prompt': f'What is ({num(rr)}){sup(k)} + ({num(rr)}){sup(k + 1)} + ({num(rr)}){sup(k + 2)} + …, going on forever?',
        'right': (num(val), R(val)),
        'reason': f'The first term is ({num(rr)}){sup(k)} = {num(first)} and the ratio is {num(rr)}, so the sum is ({num(first)})/(1 − {num(rr)}) = {num(val)}.',
        'wrongs': [
            (num(1 / (1 - rr)), R(1 / (1 - rr)), 'used 1/(1 − r), which starts at the power 0.'),
            (num(rr ** (k + 1) / (1 - rr)), R(rr ** (k + 1) / (1 - rr)), 'started one term too late.'),
            (num(first / (1 + rr)), R(first / (1 + rr)), 'used 1 + r instead of 1 − r.'),
        ],
        'moral': 'A geometric series sums to (first term)/(1 − r).',
        'params': {'r': [rr.numerator, rr.denominator], 'k': k}, 'steps': 2, 'size': 2,
    }


def ser_telescope(r):
    k = r.randint(1, 6)
    gap = r.choice([1, 1, 2])
    terms = ' + '.join(f'1/({n}·{n + gap})' for n in range(k, k + 3)) + ' + …'
    if gap == 1:
        val = F(1, k)
        reason = f'Each term splits: 1/(n(n + 1)) = 1/n − 1/(n + 1). Added up, everything cancels except the first 1/{k}{"" if k > 1 else ", which is 1"}.'
        third = (num(F(1, k + 1)), R(F(1, k + 1)), 'cancelled one term too many.')
    else:
        val = (F(1, k) + F(1, k + 1)) / 2
        reason = f'Each term splits: 1/(n(n + 2)) = ½(1/n − 1/(n + 2)). Added up, everything cancels except ½(1/{k} + 1/{k + 1}) = {num(val)}.'
        third = (num(F(1, k)), R(F(1, k)), 'cancelled as if each term were 1/n − 1/(n + 1): with a gap of 2, two terms survive, and there is a ½.')
    return {
        'title': 'Collapsing sum',
        'prompt': f'What is {terms}, going on forever?',
        'right': (num(val), R(val)),
        'reason': reason,
        'wrongs': [
            ('It diverges: there are infinitely many terms', 'diverges', 'infinitely many terms can have a finite sum when they shrink fast enough.'),
            (num(F(1, k * (k + gap))), R(F(1, k * (k + gap))), 'gave the first term, not the sum.'),
            third,
        ],
        'moral': 'Split each term, and watch the sum collapse.',
        'params': {'k': k, 'gap': gap}, 'steps': 3, 'size': 2,
    }


# ================================================================ Sunday capstones

def cap_tangent_line(r):
    a = r.randint(-3, 3)
    b = r.randint(-4, 4)
    need(a != 0, 'too easy')
    f = poly([(1, 2), (b, 1)])
    m = 2 * a + b
    y0 = a * a + b * a
    c = y0 - m * a
    need(m != 0 and c != 0 and y0 != 0, 'too special')
    return {
        'title': 'The tangent line',
        'prompt': f'What is the tangent line to y = {f} at x = {num(a)}?',
        'right': (f'y = {lin(m, c)}', m * x + c),
        'reason': f'The slope is the derivative, {poly([(2, 1), (b, 0)])}, at {num(a)}: {num(m)}. The line passes through ({num(a)}, {num(y0)}): y − {paren(num(y0))} = {num(m)}(x − {paren(num(a))}), so y = {lin(m, c)}.',
        'wrongs': [
            (f'y = {lin(m, y0)}', m * x + y0, f'used the point\'s height, {num(y0)}, as the intercept; the line must pass through ({num(a)}, {num(y0)}).'),
            (f'y = {lin(m, 0)}', m * x + 0, 'got the slope but forgot to move the line to the point.'),
            (f'y = {lin(y0, c) if y0 != 0 else 0}', y0 * x + c, f'swapped the slope and the height: the slope is the derivative, {num(m)}.'),
        ],
        'moral': 'A tangent line needs the slope and the point.',
        'params': {'a': a, 'b': b}, 'steps': 4, 'size': 3,
    }


def cap_ftc(r):
    a = r.randint(0, 2)
    c = r.randint(1, 6)
    b = r.randint(a + 1, 4)
    val = b * b + c
    F_b = F(b ** 3, 3) + c * b - (F(a ** 3, 3) + c * a)
    return {
        'title': 'Undo and redo',
        'prompt': f'G(x) = ∫ from {a} to x of (t² + {c}) dt. What is G′({b})?',
        'right': (str(val), sp.Integer(val)),
        'reason': f'The fundamental theorem of calculus: differentiating an integral up to x gives back the integrand at x. So G′({b}) = {b}² + {c} = {val}.',
        'wrongs': [
            (num(F_b), R(F_b), f'that\'s G({b}) itself, the area, not its rate of change.'),
            (str(2 * b), sp.Integer(2 * b), 'differentiated the integrand as well.'),
            (str(val - (a * a + c)), sp.Integer(val - (a * a + c)), f'subtracted the integrand at the lower bound, {a}; the fixed bound adds only a constant to G.'),
        ],
        'moral': 'The derivative of the area function is the height of the curve.',
        'params': {'a': a, 'b': b, 'c': c}, 'steps': 4, 'size': 3,
    }


def cap_difference_quotient(r):
    n = r.choice([2, 3, 4])
    a = r.choice([1, 2, 3, -1, -2])
    val = n * a ** (n - 1)
    return {
        'title': 'A derivative in disguise',
        'prompt': f'What is the limit of (({num(a)} + h){sup(n)} − {paren(num(a ** n))}) / h as h → 0?',
        'right': (num(val), sp.Integer(val)),
        'reason': f'This is the definition of the derivative of x{sup(n)} at x = {num(a)}. The derivative is {n}{xpow(n - 1)}, which is {num(val)} there.',
        'wrongs': [
            ('It doesn\'t exist (0/0)', 'dne', '0/0 is a signal to simplify: this is exactly how a derivative is defined.'),
            ('0', sp.Integer(0), 'put h = 0 in the top only.'),
            (num(a ** n), sp.Integer(a ** n), f'gave the value of x{sup(n)} at {num(a)}, not its slope.'),
        ],
        'moral': 'A derivative is a 0/0 limit that has a value.',
        'params': {'n': n, 'a': a}, 'steps': 4, 'size': 2,
    }


def cap_improper(r):
    p = r.choice([1, 2, 2, 3, 3, F(1, 2)])
    a = r.choice([1, 2, 3])
    p = F(p)
    shown = 'x' if p == 1 else ('√x' if p == F(1, 2) else xpow(int(p)))
    like_square = F(1, a)
    if p > 1:
        val = F(a) ** (1 - p) / (p - 1)
        anti = '−1/x' if p == 2 else '−1/(2x²)'
        right = (num(val), R(val))
        reason = f'An antiderivative is {anti}. As x → ∞ it goes to 0, so the integral is 0 minus its value at {a}: {num(val)}.'
        wrongs = [
            ('It diverges: the region is infinitely long', 'diverges', 'an infinitely long region can have finite area if the curve falls fast enough.'),
            ('0', sp.Integer(0), 'the curve approaches 0, but the area under it doesn\'t vanish.'),
            (num(-val), -R(val), f'took the value at {a} away from the wrong end: it is F(∞) − F({a}), and F({a}) is negative.'),
        ]
    else:
        right = ('It diverges: there is no finite area', 'diverges')
        reason = f'An antiderivative is {"ln x" if p == 1 else "2√x"}, which grows without bound, so the area is infinite even though 1/{shown} → 0.'
        wrongs = [
            ('0', sp.Integer(0), 'the curve approaches 0, but the area under it keeps growing.'),
            ('It converges, since 1/' + shown + ' → 0', 'converges', 'the curve must fall fast enough, not just reach 0: faster than 1/x.'),
            (num(like_square), R(like_square), f'treated it like 1/x², which falls fast enough; 1/{shown} falls too slowly.'),
        ]
    return {
        'title': 'An endless area',
        'prompt': f'What is ∫ from {a} to ∞ of 1/{shown} dx?',
        'right': right, 'reason': reason, 'wrongs': wrongs,
        'moral': 'An infinite region can have finite area, but only if the curve falls fast enough.',
        'params': {'p': [p.numerator, p.denominator], 'a': a}, 'steps': 4, 'size': 2,
    }


def cap_min_sum(r):
    s = r.choice([2, 3, 4, 5, 6, 7, 8, 10])
    k = s * s
    return {
        'title': 'The lowest point',
        'prompt': f'For x > 0, what is the smallest value of x + {k}/x?',
        'right': (str(2 * s), sp.Integer(2 * s)),
        'reason': f'The derivative 1 − {k}/x² is 0 at x = {s}, and the value there is {s} + {k}/{s} = {2 * s}. (The second derivative, {2 * k}/x³, is positive, so it is a minimum.)',
        'wrongs': [
            (str(s), sp.Integer(s), f'that\'s where the minimum is, x = {s}, not its value.'),
            (str(1 + k), sp.Integer(1 + k), 'tried x = 1 instead of finding where the slope is zero.'),
            (str(k), sp.Integer(k), f'solved x² = {k} and stopped at x² instead of x.'),
        ],
        'moral': 'Find where the slope is zero, then put that x back in.',
        'params': {'k': k}, 'steps': 4, 'size': 2,
    }


# ================================================================ the catalog

TEMPLATES = {
    # key: (concept, level, make)
    'lim-plug': ('limits', 1, lim_plug),
    'lim-recip': ('limits', 1, lim_recip),
    'lim-factor': ('limits', 2, lim_factor),
    'lim-sin': ('limits', 2, lim_sin),
    'lim-infinity': ('limits', 3, lim_infinity),
    'lim-jump': ('limits', 3, lim_jump),
    'der-power': ('derivatives', 1, der_power),
    'der-poly': ('derivatives', 1, der_poly),
    'der-chain-trig': ('derivatives', 2, der_chain_trig),
    'der-exp': ('derivatives', 2, der_exp),
    'der-ln': ('derivatives', 2, der_ln),
    'der-product': ('derivatives', 2, der_product),
    'der-chain-power': ('derivatives', 3, der_chain_power),
    'der-quotient': ('derivatives', 3, der_quotient),
    'int-plus-c': ('integrals', 1, int_plus_c),
    'int-triangle': ('integrals', 1, int_triangle),
    'int-negative-power': ('integrals', 2, int_negative_power),
    'int-bounds': ('integrals', 2, int_bounds),
    'int-reverse-trig': ('integrals', 2, int_reverse_trig),
    'int-reverse-exp': ('integrals', 3, int_reverse_exp),
    'int-signed': ('integrals', 3, int_signed),
    'app-tangent': ('applications', 1, app_tangent),
    'app-velocity': ('applications', 1, app_velocity),
    'app-area-between': ('applications', 2, app_area_between),
    'app-max-product': ('applications', 2, app_max_product),
    'app-wall': ('applications', 3, app_wall),
    'app-rates': ('applications', 3, app_rates),
    'ser-geometric': ('series', 1, ser_geometric),
    'ser-partial': ('series', 1, ser_partial),
    'ser-diverge': ('series', 2, ser_diverge),
    'ser-repeating': ('series', 2, ser_repeating),
    'ser-harmonic': ('series', 3, ser_harmonic),
    'ser-start': ('series', 3, ser_start),
    'ser-telescope': ('series', 3, ser_telescope),
    # Sunday capstones mix several ideas; in Unlimited they are filed as "mixed", level 3.
    'cap-tangent-line': ('mixed', 4, cap_tangent_line),
    'cap-ftc': ('mixed', 4, cap_ftc),
    'cap-difference-quotient': ('mixed', 4, cap_difference_quotient),
    'cap-improper': ('mixed', 4, cap_improper),
    'cap-min-sum': ('mixed', 4, cap_min_sum),
}
