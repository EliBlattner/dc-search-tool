from flask import Flask, render_template, request, jsonify
import os
import re

HERE = os.path.dirname(__file__)
PREFERRED_PATHS = [
    os.path.join(HERE, 'dc_pgp_from_lds.txt'),
    os.path.join(HERE, 'd&c_cleaned.txt'),
    os.path.join(HERE, 'd&c.txt'),
]

VERSE_RE = re.compile(r'^([A-Za-z0-9 &\-]+?)\s+(\d+):(\d+)\s+(.*)$')

app = Flask(__name__, static_folder='static', template_folder='templates')

_CACHE = {'path': None, 'entries': [], 'books': []}


def resolve_data_path():
    for path in PREFERRED_PATHS:
        if os.path.exists(path) and os.path.getsize(path) > 0:
            return path
    return PREFERRED_PATHS[-1]


def load_entries():
    path = resolve_data_path()
    if _CACHE['path'] == path and _CACHE['entries']:
        return _CACHE['entries'], _CACHE['books'], path

    entries = []
    books = []
    seen_books = set()

    try:
        with open(path, 'r', encoding='utf-8') as f:
            for i, raw in enumerate(f.read().splitlines(), start=1):
                line = raw.strip()
                if not line:
                    continue
                m = VERSE_RE.match(line)
                if not m:
                    continue
                book, chapter, verse, text = m.groups()
                chapter_num = int(chapter)
                verse_num = int(verse)
                ref = f"{book} {chapter_num}:{verse_num}"
                entry = {
                    'line': i,
                    'book': book,
                    'chapter': chapter_num,
                    'verse': verse_num,
                    'ref': ref,
                    'text': text,
                    'raw': line,
                }
                entries.append(entry)
                if book not in seen_books:
                    seen_books.add(book)
                    books.append(book)
    except Exception:
        entries = []
        books = []

    _CACHE['path'] = path
    _CACHE['entries'] = entries
    _CACHE['books'] = books
    return entries, books, path


def occurrences(haystack: str, needle: str):
    out = []
    if not needle:
        return out
    h = haystack.lower()
    n = needle.lower()
    step = max(1, len(n))
    start = 0
    while True:
        idx = h.find(n, start)
        if idx == -1:
            break
        out.append((idx, idx + len(n)))
        start = idx + step
    return out


def parse_limit(raw: str):
    if raw == 'all':
        return None
    try:
        val = int(raw)
        if val <= 0:
            return 100
        return min(val, 1000)
    except Exception:
        return 100


def parse_positive_int(raw: str, default: int):
    try:
        value = int(raw)
        return value if value > 0 else default
    except Exception:
        return default


def maybe_filter_book(entries, book):
    if not book:
        return entries
    return [e for e in entries if e['book'] == book]


def simple_search(entries, query):
    results = []
    for e in entries:
        hits = occurrences(e['text'], query)
        for start, end in hits:
            results.append({
                'ref': e['ref'],
                'book': e['book'],
                'text': e['text'],
                'start': start,
                'end': end,
            })
    return results


def within_chars(pos_a, pos_b, max_chars):
    return abs(pos_a - pos_b) <= max_chars


def proximity_search(entries, t1, t2, d12, t3='', d23=0):
    results = []
    has_t3 = bool(t3.strip())
    for e in entries:
        p1 = [a for a, _ in occurrences(e['text'], t1)]
        p2 = [a for a, _ in occurrences(e['text'], t2)]
        if not p1 or not p2:
            continue

        if not has_t3:
            found = False
            for a in p1:
                for b in p2:
                    if within_chars(a, b, d12):
                        results.append({'ref': e['ref'], 'book': e['book'], 'text': e['text']})
                        found = True
                        break
                if found:
                    break
            continue

        p3 = [a for a, _ in occurrences(e['text'], t3)]
        if not p3:
            continue

        found = False
        for a in p1:
            for b in p2:
                if not within_chars(a, b, d12):
                    continue
                for c in p3:
                    if within_chars(b, c, d23):
                        results.append({'ref': e['ref'], 'book': e['book'], 'text': e['text']})
                        found = True
                        break
                if found:
                    break
            if found:
                break
    return results


def bool_eval(found_a, found_b, op):
    if op == 'OR':
        return found_a or found_b
    if op == 'AND NOT':
        return found_a and not found_b
    return found_a and found_b


def boolean_search(entries, t1, t2, op12='AND', t3='', op23='AND'):
    results = []
    has_t3 = bool(t3.strip())
    for e in entries:
        f1 = bool(occurrences(e['text'], t1))
        f2 = bool(occurrences(e['text'], t2))
        first = bool_eval(f1, f2, op12)
        if not has_t3:
            if first:
                results.append({'ref': e['ref'], 'book': e['book'], 'text': e['text']})
            continue

        f3 = bool(occurrences(e['text'], t3))
        final = bool_eval(first, f3, op23)
        if final:
            results.append({'ref': e['ref'], 'book': e['book'], 'text': e['text']})
    return results


@app.route('/')
def home():
    entries, books, path = load_entries()
    return render_template('home.html', source=os.path.basename(path), books=books, total=len(entries))


@app.route('/simple')
def simple_page():
    entries, books, path = load_entries()
    query = request.args.get('q', '').strip()
    book = request.args.get('book', '')
    view = request.args.get('view', '100')
    limit = parse_limit(view)

    scoped = maybe_filter_book(entries, book)
    results = simple_search(scoped, query) if query else []
    shown = results if limit is None else results[:limit]

    return render_template(
        'simple.html',
        source=os.path.basename(path),
        books=books,
        query=query,
        book=book,
        view=view,
        total=len(results),
        results=shown,
    )


@app.route('/proximity')
def proximity_page():
    entries, books, path = load_entries()
    t1 = request.args.get('t1', '').strip()
    t2 = request.args.get('t2', '').strip()
    t3 = request.args.get('t3', '').strip()
    d12 = parse_positive_int(request.args.get('d12', '80'), 80)
    d23 = parse_positive_int(request.args.get('d23', '80'), 80)
    book = request.args.get('book', '')
    view = request.args.get('view', '100')
    limit = parse_limit(view)

    scoped = maybe_filter_book(entries, book)
    results = []
    if t1 and t2:
        results = proximity_search(scoped, t1, t2, max(1, d12), t3, max(1, d23))
    shown = results if limit is None else results[:limit]

    return render_template(
        'proximity.html',
        source=os.path.basename(path),
        books=books,
        t1=t1,
        t2=t2,
        t3=t3,
        d12=d12,
        d23=d23,
        book=book,
        view=view,
        total=len(results),
        results=shown,
    )


@app.route('/boolean')
def boolean_page():
    entries, books, path = load_entries()
    t1 = request.args.get('t1', '').strip()
    t2 = request.args.get('t2', '').strip()
    t3 = request.args.get('t3', '').strip()
    op12 = request.args.get('op12', 'AND')
    op23 = request.args.get('op23', 'AND')
    book = request.args.get('book', '')
    view = request.args.get('view', '100')
    limit = parse_limit(view)

    scoped = maybe_filter_book(entries, book)
    results = []
    if t1 and t2:
        results = boolean_search(scoped, t1, t2, op12, t3, op23)
    shown = results if limit is None else results[:limit]

    return render_template(
        'boolean.html',
        source=os.path.basename(path),
        books=books,
        t1=t1,
        t2=t2,
        t3=t3,
        op12=op12,
        op23=op23,
        book=book,
        view=view,
        total=len(results),
        results=shown,
    )


@app.route('/browse')
def browse_page():
    entries, books, path = load_entries()
    sections = []
    for b in books:
        sections.append({'book': b, 'count': sum(1 for e in entries if e['book'] == b)})
    return render_template('browse.html', source=os.path.basename(path), sections=sections)


@app.route('/legal')
def legal_page():
    entries, books, path = load_entries()
    return render_template('legal.html', source=os.path.basename(path))


@app.route('/book/<path:book_name>')
def book_page(book_name):
    entries, books, path = load_entries()
    if book_name not in books:
        return render_template('book.html', source=os.path.basename(path), book=book_name, chapters=[], current_chapter='all', verses=[]), 404

    chapter_param = request.args.get('chapter', 'all')
    book_entries = [e for e in entries if e['book'] == book_name]
    chapters = sorted({e['chapter'] for e in book_entries})

    if chapter_param == 'all':
        verses = book_entries
    else:
        try:
            chapter_num = int(chapter_param)
        except Exception:
            chapter_num = chapters[0] if chapters else 1
        verses = [e for e in book_entries if e['chapter'] == chapter_num]
        chapter_param = str(chapter_num)

    return render_template(
        'book.html',
        source=os.path.basename(path),
        book=book_name,
        chapters=chapters,
        current_chapter=chapter_param,
        verses=verses,
    )


@app.route('/search')
def search_api():
    entries, books, path = load_entries()
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify(total=0, results=[], source=os.path.basename(path))
    results = simple_search(entries, q)
    return jsonify(total=len(results), results=results[:200], source=os.path.basename(path))


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '8000'))
    app.run(host='0.0.0.0', port=port, threaded=True)
