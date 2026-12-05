"""Render dialect-neutral SQL templates (sql/templates/*.sql) into SQLite and PostgreSQL scripts.

    python database/render_sql.py            # writes sql/*.sql (SQLite) and sql/postgres/*.sql (PostgreSQL)

Macros ({{NAME(args)}}) exist only for constructs whose syntax differs between engines:
  DAYS(a,b)   whole days a-b           YEAR(x) / MONTH(x)      integer parts
  YM(x)       'YYYY-MM' text           YQ(x)    'YYYY-Qn' text
  D(lit)      date literal             M(obj)   analytical-mart object name (SQLite prefix / PostgreSQL schema)
  CREATE_SCHEMA()  PostgreSQL schema   DROP_SCHEMA()
Everything else in the templates is ANSI SQL that both engines accept.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def split_args(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip()); cur = ""
        else:
            cur += ch
    out.append(cur.strip())
    return out


def macros(dialect, schema):
    sq = dialect == "sqlite"
    return {
        "DAYS": (lambda a, b: f"CAST(julianday({a}) - julianday({b}) AS INTEGER)") if sq else (lambda a, b: f"(({a})::date - ({b})::date)"),
        "YEAR": (lambda x: f"CAST(strftime('%Y', {x}) AS INTEGER)") if sq else (lambda x: f"CAST(EXTRACT(YEAR FROM ({x})::date) AS INTEGER)"),
        "MONTH": (lambda x: f"CAST(strftime('%m', {x}) AS INTEGER)") if sq else (lambda x: f"CAST(EXTRACT(MONTH FROM ({x})::date) AS INTEGER)"),
        "YM": (lambda x: f"strftime('%Y-%m', {x})") if sq else (lambda x: f"to_char(({x})::date, 'YYYY-MM')"),
        "YQ": (lambda x: f"(strftime('%Y', {x}) || '-Q' || ((CAST(strftime('%m', {x}) AS INTEGER) + 2) / 3))") if sq
        else (lambda x: f"(to_char(({x})::date, 'YYYY') || '-Q' || to_char(({x})::date, 'Q'))"),
        "D": (lambda x: f"'{x}'") if sq else (lambda x: f"DATE '{x}'"),
        "M": (lambda o: f"mart_{schema}_{o}") if sq else (lambda o: f"analytics_{schema}.{o}"),
        "CREATE_SCHEMA": (lambda: "-- (SQLite has no schemas: marts are views named mart_<schema>_<object>)") if sq
        else (lambda: f"CREATE SCHEMA IF NOT EXISTS analytics_{schema};"),
        "DROP_SCHEMA": (lambda: "") if sq else (lambda: f"DROP SCHEMA IF EXISTS analytics_{schema} CASCADE;"),
    }


PAT = re.compile(r"\{\{\s*([A-Z_]+)\s*\(")


def render(text, dialect, schema):
    mac = macros(dialect, schema)
    while True:
        m = PAT.search(text)
        if not m:
            return text
        name = m.group(1)
        i, depth = m.end(), 1
        while depth:
            depth += {"(": 1, ")": -1}.get(text[i], 0)
            i += 1
        inner = text[m.end(): i - 1]
        close = re.compile(r"\s*\}\}").match(text, i)
        if not close:
            raise ValueError(f"unterminated macro {name} near {text[m.start():m.start() + 60]!r}")
        # arguments may themselves contain macros -> render them first
        args = [render(a, dialect, schema) for a in split_args(inner)] if inner.strip() else []
        text = text[: m.start()] + mac[name](*args) + text[close.end():]


def main():
    cfg = json.load(open(os.path.join(ROOT, "config", "project.json")))
    schema = cfg["schema"]
    tdir = os.path.join(ROOT, "sql", "templates")
    os.makedirs(os.path.join(ROOT, "sql", "postgres"), exist_ok=True)
    n = 0
    for f in sorted(os.listdir(tdir)):
        if not f.endswith(".sql"):
            continue
        text = open(os.path.join(tdir, f)).read()
        for dialect, out in (("sqlite", os.path.join(ROOT, "sql", f)), ("postgres", os.path.join(ROOT, "sql", "postgres", f))):
            hdr = f"-- GENERATED from sql/templates/{f} by database/render_sql.py ({dialect} dialect). Edit the template, not this file.\n"
            with open(out, "w") as fh:
                fh.write(hdr + render(text, dialect, schema))
        n += 1
    print(f"rendered {n} templates for schema '{schema}'")


if __name__ == "__main__":
    main()
