"""Numbers as they are spoken: '$1.5B' -> 'one point five billion dollars', '42%' -> 'forty two percent', '2026' -> 'twenty twenty six'.

Used twice: to tell the voice what to say, and to compare script and transcript (a speech-to-text model may write
'fourteen' or '14', and '22.5' or '22 and a half', for the same audio).
"""
import re
ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = '_ _ twenty thirty forty fifty sixty seventy eighty ninety'.split()
SCALE = {'k': 'thousand', 'm': 'million', 'b': 'billion', 't': 'trillion', 'bn': 'billion'}
MONEY = {'$': 'dollars', '€': 'euros', '£': 'pounds', '₹': 'rupees'}

def whole(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + (' ' + ONES[n % 10] if n % 10 else '')
    if n < 1000: return ONES[n // 100] + ' hundred' + (' ' + whole(n % 100) if n % 100 else '')
    for size, name in ((10 ** 12, 'trillion'), (10 ** 9, 'billion'), (10 ** 6, 'million'), (1000, 'thousand')):
        if n >= size: return whole(n // size) + ' ' + name + (' ' + whole(n % size) if n % size else '')

def year(n):
    a, b = divmod(n, 100)
    return whole(n) if n % 1000 < 10 else whole(a) + (' hundred' if b == 0 else ' oh ' + ONES[b] if b < 10 else ' ' + whole(b))

NUM = re.compile(r'(?<![\w.])([$€£₹])?(\d(?:[\d,]*\d)?)(?:\.(\d+))?(?:(bn|[kmbt])\b|\s+(thousand|million|billion|trillion)\b)?(\s?%)?(?!\w)', re.I)
def spoken(text):
    def one(m):
        cur, i, frac, suf, word, pct = m.groups(); n = int(i.replace(',', ''))
        plain = not (cur or frac or suf or word or pct or ',' in i)
        out = year(n) if plain and len(i) == 4 and 1100 <= n <= 2099 else whole(n)
        if out is None: return m.group(0)
        if frac: out += ' point ' + ' '.join(ONES[int(d)] for d in frac)
        scale = SCALE[suf.lower()] if suf else word
        return out + (f' {scale}' if scale else '') + (' percent' if pct else '') + (f' {MONEY[cur]}' if cur else '')
    text = NUM.sub(one, text)
    return re.sub(r'\b([a-z]+) and a half\b', lambda m: f'{m.group(1)} point five' if m.group(1) in ONES or m.group(1) in TENS else m.group(0), text, flags=re.I)

if __name__ == '__main__':
    for a, b in {'14 orbits in 22.5 hours': 'fourteen orbits in twenty two point five hours', '22 and a half hours': 'twenty two point five hours', 'twenty two and a half hours': 'twenty two point five hours',
                 '$1.5B raised': 'one point five billion dollars raised', '$5 billion': 'five billion dollars', '42% of': 'forty two percent of', 'in 2026.': 'in twenty twenty six.', 'since 2000': 'since two thousand', '1905': 'nineteen oh five',
                 '1,250 users': 'one thousand two hundred fifty users', '100x faster': '100x faster', 'GPT5 v2': 'GPT5 v2', '7 or 8': 'seven or eight', 'in 1976, and': 'in nineteen seventy six, and', '8, 9': 'eight, nine', 'a day and a half': 'a day and a half'}.items():
        assert spoken(a) == b, (a, spoken(a), b)
    print('ok')
