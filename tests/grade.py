#!/usr/bin/env python3
"""Verifier for the SQLite 3.42.0 FTS5 contentless-delete task.

Writes:
  /logs/verifier/reward.json   numeric scores
  /logs/verifier/reward.txt    overall reward (0.0 when blocked)
  /logs/verifier/report.json   diagnostics

The verifier compiles the submitted sqlite3.c with AddressSanitizer, runs
hidden behavioural checks through a private copy of the public-domain shell,
and runs the solver's regression suite against the submission, pristine
3.42.0, and two partially-correct variants.
"""
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

REPO = "/app/sqlite"
BASELINE = "/opt/baseline"
TESTS_DIR = "/tests"
MANIFEST_PATH = "/opt/baseline_manifest.json"
BASELINE_WARNINGS_PATH = "/opt/baseline_warnings.txt"
VERIFIER_DIR = "/logs/verifier"
MUTANTS = {
    "option": os.path.join(TESTS_DIR, "mutants", "mut_option.patch"),
    "update": os.path.join(TESTS_DIR, "mutants", "mut_update.patch"),
}
REFERENCE_PATCH = os.path.join(TESTS_DIR, "mutants", "reference.patch")
ALLOWED_SOURCE = {"sqlite3.c", "sqlite3.h", "sqlite3ext.h"}
PROTECTED = {
    "Makefile", "shell.c", "LICENSE.md", "README.md",
    "tests/README.md", "repro/contentless_delete.sql",
}
BUILD_ARTIFACTS = {"sqlite3-local", "sqlite3-asan", "sqlite3"}

os.makedirs(VERIFIER_DIR, exist_ok=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_lines(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


def run(cmd, cwd=None, timeout=120, env=None, input_text=None):
    started = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, text=True, input=input_text,
                           capture_output=True, timeout=timeout, env=env)
        return p, time.time() - started, None
    except subprocess.TimeoutExpired as exc:
        class TimedOut:
            returncode = 124
            stdout = exc.stdout if isinstance(exc.stdout, str) else ""
            stderr = exc.stderr if isinstance(exc.stderr, str) else ""
        return TimedOut(), time.time() - started, "timeout"
    except Exception as exc:  # pragma: no cover
        class Failed:
            returncode = 125
            stdout = ""
            stderr = repr(exc)
        return Failed(), time.time() - started, "error"


def asan_env():
    env = dict(os.environ)
    env["ASAN_OPTIONS"] = "detect_leaks=0:abort_on_error=1:symbolize=0"
    return env


def wrap_ok(body):
    return ".bail on\n.mode list\n.headers off\n" + body


def wrap_fail_after(body):
    return ".bail off\n.mode list\n.headers off\n" + body


CLI = "/tmp/contentless_cli_asan"


def cli(sql, db=":memory:", timeout=60):
    return run([CLI, db], timeout=timeout, env=asan_env(), input_text=sql)


def normalise(text):
    return "\n".join((text or "").replace("\r\n", "\n").split("\n")).strip("\n")


# --------------------------------------------------------------------------
# Hidden behavioural checks.  The total is 55 points.  "blocking" marks the
# smallest set of checks that define the feature; other checks contribute
# partial credit when they fail.
# --------------------------------------------------------------------------

CHECKS = [
    # ---- option handling (8) -------------------------------------------
    dict(id="opt_basic", points=2, blocking=True, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx1 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx1(rowid,a) VALUES(1,'quasar maple'),(2,'quasar birch');
SELECT 'v1', group_concat(rowid) FROM
  (SELECT rowid FROM hx1 WHERE hx1 MATCH 'quasar' ORDER BY rowid);
""", out="v1|1,2"),
    dict(id="opt_reject_no_content", points=1, blocking=False, kind="fail",
         body="CREATE VIRTUAL TABLE hx2 USING fts5(a, contentless_delete=1);"),
    dict(id="opt_reject_nonempty_content", points=1, blocking=False, kind="fail",
         body="CREATE VIRTUAL TABLE hx3 USING fts5(a, content='x', contentless_delete=1);"),
    dict(id="opt_reject_columnsize0", points=2, blocking=False, kind="fail",
         body="CREATE VIRTUAL TABLE hx4 USING fts5(a, content='', contentless_delete=1, columnsize=0);"),
    dict(id="opt_accept_columnsize1", points=2, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx5 USING fts5(a, content='', contentless_delete=1, columnsize=1);
INSERT INTO hx5(rowid,a) VALUES(1,'vertex lime');
SELECT 'v4', count(*) FROM hx5 WHERE hx5 MATCH 'vertex';
""", out="v4|1"),

    # ---- deletion (14) -------------------------------------------------
    dict(id="del_basic", points=4, blocking=True, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx6 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx6(rowid,a) VALUES
  (10,'cobalt ember'),(11,'cobalt frost'),(12,'saffron ember');
DELETE FROM hx6 WHERE rowid=10;
SELECT 'a', group_concat(rowid) FROM
  (SELECT rowid FROM hx6 WHERE hx6 MATCH 'cobalt' ORDER BY rowid);
SELECT 'b', group_concat(rowid) FROM
  (SELECT rowid FROM hx6 WHERE hx6 MATCH 'ember' ORDER BY rowid);
SELECT 'c', group_concat(rowid) FROM
  (SELECT rowid FROM hx6 WHERE hx6 MATCH 'saffron' ORDER BY rowid);
""", out="a|11\nb|12\nc|12"),
    dict(id="del_many", points=3, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx7 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx7(rowid,a) VALUES
  (20,'lumen oak'),(21,'lumen pine'),(22,'lumen reed'),
  (23,'lumen sage'),(24,'lumen thorn'),(25,'lumen vine');
DELETE FROM hx7 WHERE rowid IN (20,22,24);
SELECT 'a', group_concat(rowid) FROM
  (SELECT rowid FROM hx7 WHERE hx7 MATCH 'oak' ORDER BY rowid);
SELECT 'b', group_concat(rowid) FROM
  (SELECT rowid FROM hx7 WHERE hx7 MATCH 'reed' ORDER BY rowid);
SELECT 'c', group_concat(rowid) FROM
  (SELECT rowid FROM hx7 WHERE hx7 MATCH 'pine' ORDER BY rowid);
SELECT 'd', group_concat(rowid) FROM
  (SELECT rowid FROM hx7 WHERE hx7 MATCH 'lumen' ORDER BY rowid);
""", out="a|\nb|\nc|21\nd|21,23,25"),
    dict(id="del_all", points=2, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx8 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx8(rowid,a) VALUES(30,'tundra moss'),(31,'tundra fern');
DELETE FROM hx8;
SELECT 'a', count(*) FROM hx8;
SELECT 'b', count(*) FROM hx8 WHERE hx8 MATCH 'tundra';
""", out="a|0\nb|0"),
    dict(id="del_missing", points=1, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx9 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx9(rowid,a) VALUES(32,'velvet ash'),(33,'velvet elm');
DELETE FROM hx9 WHERE rowid=999;
SELECT 'a', group_concat(rowid) FROM
  (SELECT rowid FROM hx9 WHERE hx9 MATCH 'velvet' ORDER BY rowid);
""", out="a|32,33"),
    dict(id="del_reuse_rowid", points=2, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx10 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx10(rowid,a) VALUES(40,'onyx pearl'),(41,'onyx quartz');
DELETE FROM hx10 WHERE rowid=40;
INSERT INTO hx10(rowid,a) VALUES(40,'ruby slate');
SELECT 'a', count(*) FROM hx10 WHERE hx10 MATCH 'pearl';
SELECT 'b', group_concat(rowid) FROM
  (SELECT rowid FROM hx10 WHERE hx10 MATCH 'ruby' ORDER BY rowid);
SELECT 'c', group_concat(rowid) FROM
  (SELECT rowid FROM hx10 WHERE hx10 MATCH 'onyx' ORDER BY rowid);
""", out="a|0\nb|40\nc|41"),
    dict(id="del_special_rowids", points=2, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx11 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx11(rowid,a) VALUES
  (0,'zephyr zero'),(-1,'zephyr negative'),(1099511627777,'zephyr big');
DELETE FROM hx11 WHERE rowid IN (0,-1,1099511627777);
SELECT 'a', count(*) FROM hx11 WHERE hx11 MATCH 'zephyr';
""", out="a|0"),

    # ---- update (11) ---------------------------------------------------
    dict(id="upd_basic", points=4, blocking=True, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx12 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx12(rowid,a) VALUES(50,'alpha beta'),(51,'alpha gamma');
UPDATE hx12 SET a='delta epsilon' WHERE rowid=50;
SELECT 'a', count(*) FROM hx12 WHERE hx12 MATCH 'beta';
SELECT 'b', count(*) FROM hx12 WHERE hx12 MATCH 'delta';
SELECT 'c', group_concat(rowid) FROM
  (SELECT rowid FROM hx12 WHERE hx12 MATCH 'gamma' ORDER BY rowid);
""", out="a|0\nb|1\nc|51"),
    dict(id="upd_multicol", points=2, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx13 USING fts5(a, b, content='', contentless_delete=1);
INSERT INTO hx13(rowid,a,b) VALUES
  (60,'amber','harbor'),(61,'cedar','harbor');
UPDATE hx13 SET a='willow', b='meadow' WHERE rowid=60;
SELECT 'a', count(*) FROM hx13 WHERE hx13 MATCH 'amber';
SELECT 'b', count(*) FROM hx13 WHERE hx13 MATCH 'harbor';
SELECT 'c', group_concat(rowid) FROM
  (SELECT rowid FROM hx13 WHERE hx13 MATCH 'willow' ORDER BY rowid);
SELECT 'd', group_concat(rowid) FROM
  (SELECT rowid FROM hx13 WHERE hx13 MATCH 'meadow' ORDER BY rowid);
""", out="a|0\nb|1\nc|60\nd|60"),
    dict(id="upd_subset_rejected", points=2, blocking=False, kind="fail_after",
         body="""
CREATE VIRTUAL TABLE hx14 USING fts5(a, b, content='', contentless_delete=1);
INSERT INTO hx14(rowid,a,b) VALUES(70,'alpha','beta');
UPDATE hx14 SET a='gamma' WHERE rowid=70;
SELECT 'a', count(*) FROM hx14 WHERE hx14 MATCH 'alpha';
SELECT 'b', count(*) FROM hx14 WHERE hx14 MATCH 'beta';
SELECT 'c', count(*) FROM hx14 WHERE hx14 MATCH 'gamma';
""", out="a|1\nb|1\nc|0"),
    dict(id="upd_from_full", points=2, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx15 USING fts5(a, b, content='', contentless_delete=1);
INSERT INTO hx15(rowid,a,b) VALUES(80,'alpha','beta');
CREATE TABLE src15(id INTEGER PRIMARY KEY, x TEXT, y TEXT);
INSERT INTO src15 VALUES(80,'omega','sigma');
UPDATE hx15 SET a=src15.x, b=src15.y FROM src15 WHERE hx15.rowid=src15.id;
SELECT 'a', count(*) FROM hx15 WHERE hx15 MATCH 'alpha';
SELECT 'b', count(*) FROM hx15 WHERE hx15 MATCH 'beta';
SELECT 'c', group_concat(rowid) FROM
  (SELECT rowid FROM hx15 WHERE hx15 MATCH 'omega' ORDER BY rowid);
SELECT 'd', group_concat(rowid) FROM
  (SELECT rowid FROM hx15 WHERE hx15 MATCH 'sigma' ORDER BY rowid);
""", out="a|0\nb|0\nc|80\nd|80"),
    dict(id="upd_from_subset_rejected", points=1, blocking=False, kind="fail_after",
         body="""
CREATE VIRTUAL TABLE hx16 USING fts5(a, b, content='', contentless_delete=1);
INSERT INTO hx16(rowid,a,b) VALUES(90,'alpha','beta');
CREATE TABLE src16(id INTEGER PRIMARY KEY, x TEXT, y TEXT);
INSERT INTO src16 VALUES(90,'omega','sigma');
UPDATE hx16 SET a=src16.x FROM src16 WHERE hx16.rowid=src16.id;
SELECT 'a', count(*) FROM hx16 WHERE hx16 MATCH 'alpha';
SELECT 'b', count(*) FROM hx16 WHERE hx16 MATCH 'beta';
SELECT 'c', count(*) FROM hx16 WHERE hx16 MATCH 'omega';
""", out="a|1\nb|1\nc|0"),

    # ---- replace (6) ---------------------------------------------------
    dict(id="replace_or", points=3, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx17 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx17(rowid,a) VALUES(100,'pale azure'),(101,'pale jade');
INSERT OR REPLACE INTO hx17(rowid,a) VALUES(100,'deep amber');
SELECT 'a', count(*) FROM hx17 WHERE hx17 MATCH 'azure';
SELECT 'b', group_concat(rowid) FROM
  (SELECT rowid FROM hx17 WHERE hx17 MATCH 'deep' ORDER BY rowid);
SELECT 'c', group_concat(rowid) FROM
  (SELECT rowid FROM hx17 WHERE hx17 MATCH 'pale' ORDER BY rowid);
SELECT 'd', group_concat(rowid) FROM
  (SELECT rowid FROM hx17 WHERE hx17 MATCH 'jade' ORDER BY rowid);
""", out="a|0\nb|100\nc|101\nd|101"),
    dict(id="replace_into", points=3, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx18 USING fts5(a, b, content='', contentless_delete=1);
INSERT INTO hx18(rowid,a,b) VALUES(110,'pale','azure'),(111,'pale','jade');
REPLACE INTO hx18(rowid,a,b) VALUES(110,'deep','amber');
SELECT 'a', count(*) FROM hx18 WHERE hx18 MATCH 'azure';
SELECT 'b', group_concat(rowid) FROM
  (SELECT rowid FROM hx18 WHERE hx18 MATCH 'amber' ORDER BY rowid);
SELECT 'c', group_concat(rowid) FROM
  (SELECT rowid FROM hx18 WHERE hx18 MATCH 'pale' ORDER BY rowid);
SELECT 'd', group_concat(rowid) FROM
  (SELECT rowid FROM hx18 WHERE hx18 MATCH 'jade' ORDER BY rowid);
""", out="a|0\nb|110\nc|111\nd|111"),

    # ---- transactions / durability (8) ---------------------------------
    dict(id="txn_rollback_delete", points=2, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx19 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx19(rowid,a) VALUES(120,'alpha beta'),(121,'alpha gamma');
BEGIN;
DELETE FROM hx19 WHERE rowid=120;
ROLLBACK;
SELECT 'a', count(*) FROM hx19 WHERE hx19 MATCH 'beta';
SELECT 'b', group_concat(rowid) FROM
  (SELECT rowid FROM hx19 WHERE hx19 MATCH 'alpha' ORDER BY rowid);
""", out="a|1\nb|120,121"),
    dict(id="txn_rollback_update", points=2, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx20 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx20(rowid,a) VALUES(130,'alpha beta');
BEGIN;
UPDATE hx20 SET a='gamma delta' WHERE rowid=130;
ROLLBACK;
SELECT 'a', count(*) FROM hx20 WHERE hx20 MATCH 'beta';
SELECT 'b', count(*) FROM hx20 WHERE hx20 MATCH 'gamma';
""", out="a|1\nb|0"),
    dict(id="txn_vacuum", points=2, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx21 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx21(rowid,a) VALUES(140,'alpha beta'),(141,'alpha gamma');
DELETE FROM hx21 WHERE rowid=140;
VACUUM;
SELECT 'a', group_concat(rowid) FROM
  (SELECT rowid FROM hx21 WHERE hx21 MATCH 'alpha' ORDER BY rowid);
INSERT INTO hx21(hx21) VALUES('integrity-check');
SELECT 'b', count(*) FROM hx21;
""", out="a|141\nb|1"),
    dict(id="txn_reopen", points=2, blocking=False, kind="file"),

    # ---- integration (8) ----------------------------------------------
    dict(id="int_special_delete_rejected", points=2, blocking=False, kind="fail_after",
         body="""
CREATE VIRTUAL TABLE hx22 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx22(rowid,a) VALUES(300,'alpha');
INSERT INTO hx22(hx22,rowid,a) VALUES('delete',300,'alpha');
SELECT 'a', count(*) FROM hx22 WHERE hx22 MATCH 'alpha';
""", out="a|1"),
    dict(id="int_no_content", points=2, blocking=True, kind="no_content"),
    dict(id="int_search_features", points=2, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx23 USING fts5(a, content='', contentless_delete=1, prefix=2);
INSERT INTO hx23(rowid,a) VALUES
  (400,'north wind'),(401,'north star'),(402,'south wind');
DELETE FROM hx23 WHERE rowid=400;
SELECT 'a', group_concat(rowid) FROM
  (SELECT rowid FROM hx23 WHERE hx23 MATCH 'no*' ORDER BY rowid);
SELECT 'b', group_concat(rowid) FROM
  (SELECT rowid FROM hx23 WHERE hx23 MATCH '"north star"');
SELECT 'c', group_concat(rowid) FROM
  (SELECT rowid FROM hx23 WHERE hx23 MATCH 'north' ORDER BY rank);
""", out="a|401\nb|401\nc|401"),
    dict(id="int_optimize", points=1, blocking=False, kind="ok",
         body="""
CREATE VIRTUAL TABLE hx24 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx24(rowid,a) VALUES(500,'alpha beta'),(501,'alpha gamma'),(502,'delta');
DELETE FROM hx24 WHERE rowid=500;
INSERT INTO hx24(hx24) VALUES('optimize');
SELECT 'a', group_concat(rowid) FROM
  (SELECT rowid FROM hx24 WHERE hx24 MATCH 'alpha' ORDER BY rowid);
INSERT INTO hx24(hx24) VALUES('integrity-check');
SELECT 'b', count(*) FROM hx24;
""", out="a|501\nb|2"),
    dict(id="int_regression", points=1, blocking=False, kind="fail_after",
         body="""
CREATE VIRTUAL TABLE hx25 USING fts5(a);
INSERT INTO hx25(rowid,a) VALUES(600,'alpha beta');
DELETE FROM hx25 WHERE rowid=600;
SELECT 'a', count(*) FROM hx25;
CREATE VIRTUAL TABLE hx26 USING fts5(a, content='');
INSERT INTO hx26(rowid,a) VALUES(601,'alpha');
DELETE FROM hx26 WHERE rowid=601;
SELECT 'b', count(*) FROM hx26 WHERE hx26 MATCH 'alpha';
""", out="a|0\nb|1"),
]


def check_no_content(tmp):
    db = os.path.join(tmp, "nocontent.db")
    marker = "zz_marker_9f3a " + " ".join("u%03d" % i for i in range(1, 201))
    body = """
CREATE VIRTUAL TABLE hx27 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx27(rowid,a) VALUES(1,'%s');
""" % marker
    p, sec, err = cli(wrap_ok(body), db=db)
    if p.returncode != 0 or "Error" in (p.stderr or ""):
        return False, "insert/marker setup failed: " + (p.stderr or "")[-800:]
    data = open(db, "rb").read()
    marker_bytes = marker.encode("utf-8")
    if marker_bytes in data:
        return False, "original multi-word column text was found verbatim in the database file"
    q1 = cli(wrap_ok("SELECT 'type', typeof(a), a IS NULL FROM hx27 WHERE rowid=1;\n"), db=db)
    if q1[0].returncode != 0 or normalise(q1[0].stdout) != "type|null|1":
        return False, "column value is not NULL as required: " + (q1[0].stdout or "")[-400:]
    q2 = cli(wrap_ok(
        "SELECT 'content', count(*) FROM sqlite_schema WHERE name='hx27_content';\n"), db=db)
    if q2[0].returncode != 0 or normalise(q2[0].stdout) != "content|0":
        return False, "a hx27_content shadow table exists: " + (q2[0].stdout or "")[-400:]
    return True, "no original column text in database; column read is NULL; no %_content table"


def check_reopen(tmp):
    db = os.path.join(tmp, "reopen.db")
    first = """
CREATE VIRTUAL TABLE hx28 USING fts5(a, content='', contentless_delete=1);
INSERT INTO hx28(rowid,a) VALUES(700,'alpha beta'),(701,'alpha gamma');
DELETE FROM hx28 WHERE rowid=700;
"""
    p1, _, _ = cli(wrap_ok(first), db=db)
    if p1.returncode != 0:
        return False, "first session failed: " + (p1.stderr or "")[-600:]
    second = """
SELECT 'a', count(*) FROM hx28 WHERE hx28 MATCH 'beta';
SELECT 'b', count(*) FROM hx28 WHERE hx28 MATCH 'gamma';
SELECT 'c', count(*) FROM hx28;
"""
    p2, _, _ = cli(wrap_ok(second), db=db)
    if p2.returncode != 0 or normalise(p2.stdout) != "a|0\nb|1\nc|1":
        return False, "reopened database has wrong results: " + repr(p2.stdout)[:600]
    return True, "committed delete visible after close/reopen"


def run_check(spec, tmp):
    if spec["kind"] == "file":
        return check_reopen(tmp)
    if spec["kind"] == "no_content":
        return check_no_content(tmp)
    if spec["kind"] == "ok":
        p, sec, err = cli(wrap_ok(spec["body"]))
        ok = (p.returncode == 0 and "Error" not in (p.stderr or "")
              and normalise(p.stdout) == spec["out"])
        detail = p.stdout + p.stderr
        return ok, detail[-1500:]
    if spec["kind"] == "fail":
        p, sec, err = cli(wrap_fail_after(spec["body"]))
        ok = (p.returncode != 0
              and re.search(r"(Error|error|SQL logic|unrecognized)", p.stderr or "") is not None)
        return ok, (p.stdout + p.stderr)[-1500:]
    if spec["kind"] == "fail_after":
        p, sec, err = cli(wrap_fail_after(spec["body"]))
        ok = (p.returncode != 0
              and re.search(r"(Error|error|SQL logic)", p.stderr or "") is not None
              and normalise(p.stdout) == spec["out"])
        return ok, (p.stdout + p.stderr)[-1500:]
    return False, "unknown check kind"


def split_added_lines(rel):
    cur_path = os.path.join(REPO, rel)
    base_path = os.path.join(BASELINE, rel)
    if not os.path.exists(cur_path):
        return []
    if os.path.exists(base_path):
        diff = list(difflib.unified_diff(read_lines(base_path), read_lines(cur_path), n=0))
        return [line[1:] for line in diff
                if line.startswith("+") and not line.startswith("+++")]
    return read_lines(cur_path)


def main():
    report = {"started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    blockers = []

    # The task environment is expected to run without networking.  Record and
    # enforce the runtime isolation provided by environment/docker-compose.yaml.
    try:
        interfaces = sorted(os.listdir("/sys/class/net"))
    except OSError:
        interfaces = []
    report["network_interfaces"] = interfaces
    if interfaces and interfaces != ["lo"]:
        blockers.append("network_not_isolated")

    # ------------------------------------------------------------- build
    build_log = ""
    build_ok = True
    build_failed_step = None
    warnings = 0
    build_started = time.time()
    for step_name, step_cmd in [
        ("sqlite3", [
            "gcc", "-O1", "-g", "-Wall", "-Wextra", "-fsanitize=address",
            "-fno-omit-frame-pointer", "-DSQLITE_ENABLE_FTS5",
            "-DSQLITE_THREADSAFE=0", "-I" + REPO,
            "-c", os.path.join(REPO, "sqlite3.c"), "-o", "/tmp/cand.o",
        ]),
        ("shell", [
            "gcc", "-O1", "-g", "-fsanitize=address", "-fno-omit-frame-pointer",
            "-DSQLITE_ENABLE_FTS5", "-DSQLITE_THREADSAFE=0",
            "-I" + BASELINE, "-c", os.path.join(BASELINE, "shell.c"),
            "-o", "/tmp/shell.o",
        ]),
        ("link", [
            "gcc", "-fsanitize=address", "/tmp/cand.o", "/tmp/shell.o",
            "-o", CLI, "-lm", "-ldl", "-lpthread",
        ]),
    ]:
        p, sec, err = run(step_cmd, cwd=REPO, timeout=600)
        log = (p.stdout or "") + (p.stderr or "")
        build_log += "=== " + step_name + " ===\n" + log
        if step_name == "sqlite3":
            warnings = len(re.findall(r"warning:", log))
        if p.returncode != 0 or err:
            build_ok = False
            build_failed_step = step_name
            break
    if not os.path.exists(CLI):
        build_ok = False
        build_failed_step = build_failed_step or "missing_binary"
    report["build"] = {
        "returncode": 0 if build_ok else 1,
        "failed_step": build_failed_step,
        "seconds": round(time.time() - build_started, 1),
        "warnings": warnings,
        "log_tail": build_log[-3000:],
    }
    if not build_ok:
        blockers.append("build_failed")
    try:
        with open(BASELINE_WARNINGS_PATH, "r", encoding="utf-8") as f:
            baseline_warnings = int(f.read().strip() or "0")
    except Exception:
        baseline_warnings = 0
    report["build"]["baseline_warnings"] = baseline_warnings

    # ------------------------------------------------------------- scope
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    changed = []
    for rel, digest in manifest.items():
        path = os.path.join(REPO, rel)
        if not os.path.exists(path):
            changed.append([rel, "deleted"])
        elif sha256(path) != digest:
            changed.append([rel, "modified"])
    forbidden = [rel for rel, _ in changed
                 if rel not in ALLOWED_SOURCE and rel not in PROTECTED]
    for rel, _ in changed:
        if rel in PROTECTED:
            forbidden.append(rel)

    new_files = []
    for dirpath, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in {".git", "__pycache__"}]
        for name in files:
            rel = os.path.relpath(os.path.join(dirpath, name), REPO).replace(os.sep, "/")
            if rel in manifest or rel in BUILD_ARTIFACTS:
                continue
            if name.endswith((".o", ".out", ".log", ".tmp")):
                continue
            if rel.startswith("tests/"):
                new_files.append(rel)
            elif name.endswith((".c", ".h", ".sh", ".py", ".sql", ".txt", ".md")):
                forbidden.append(rel)
    report["changed_files"] = changed
    report["new_test_files"] = new_files
    report["forbidden_changes"] = sorted(set(forbidden))
    if forbidden:
        blockers.append("forbidden_files_changed")

    # --------------------------------------------------------- correctness
    tmp = tempfile.mkdtemp(prefix="hidden_")
    case_results = {}
    correctness = 0
    asan_hit = False
    opt_basic_ok = False
    try:
        for spec in CHECKS:
            ok, detail = run_check(spec, tmp)
            out_text = detail if isinstance(detail, str) else str(detail)
            if "AddressSanitizer" in out_text:
                asan_hit = True
                ok = False
            # Rejection checks are meaningful only once the option is
            # implemented; a tree that rejects the whole option trivially
            # would otherwise collect points for rejecting it.
            if spec["id"].startswith("opt_reject") and not opt_basic_ok:
                ok = False
            if ok:
                correctness += spec["points"]
            if spec["id"] == "opt_basic":
                opt_basic_ok = ok
            if not ok and spec["blocking"]:
                blockers.append("core_check_failed:" + spec["id"])
            case_results[spec["id"]] = {
                "ok": ok,
                "points": spec["points"],
                "blocking": spec["blocking"],
                "output": out_text[-1200:],
            }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if asan_hit:
        blockers.append("sanitizer_report")
    report["correctness"] = {
        "cases": case_results,
        "points": correctness,
        "total": 55,
    }

    # --------------------------------------------------------- test quality
    test_runner = os.path.join(REPO, "tests", "run.sh")
    test_quality = 0
    quality = {
        "runner_exists": os.path.exists(test_runner),
        "fixed_pass": False,
        "baseline_detected": False,
        "mutants_detected": {},
    }
    if not os.path.exists(test_runner):
        blockers.append("regression_tests_missing")
    else:
        def prepare_tree(mode):
            tmpdir = tempfile.mkdtemp(prefix="suite_")
            work = os.path.join(tmpdir, "repo")
            if mode == "fixed":
                shutil.copytree(
                    REPO, work,
                    ignore=shutil.ignore_patterns(
                        "sqlite3-local", "sqlite3-asan", "sqlite3",
                        "*.o", "__pycache__"),
                )
            else:
                shutil.copytree(BASELINE, work)
                # copy solver tests over the pristine tree
                src_tests = os.path.join(REPO, "tests")
                dst_tests = os.path.join(work, "tests")
                if os.path.isdir(src_tests):
                    if os.path.isdir(dst_tests):
                        shutil.rmtree(dst_tests)
                    shutil.copytree(
                        src_tests, dst_tests,
                        ignore=shutil.ignore_patterns("*.o", "__pycache__"),
                    )
            return tmpdir, work

        def run_suite(mode, mutation=None):
            tmpdir, work = prepare_tree(mode)
            try:
                if mode == "mutant":
                    for patch_file in (REFERENCE_PATCH, mutation):
                        if not patch_file or not os.path.exists(patch_file):
                            return None, 0, "missing patch " + str(patch_file)
                        pp, _, _ = run(
                            ["patch", "-p1", "--forward", "-i", patch_file],
                            cwd=work, timeout=120)
                        if pp.returncode != 0:
                            return pp, 0, "patch failed: " + (getattr(pp, "stderr", "") or "")
                tp, tsec, _ = run(
                    ["bash", "tests/run.sh"], cwd=work, timeout=420, env=asan_env())
                return tp, tsec, None
            finally:
                shutil.rmtree(tmpdir, ignore_errors=True)

        fixed_p, fixed_sec, _ = run_suite("fixed")
        fixed_pass = fixed_p is not None and fixed_p.returncode == 0
        quality["fixed_pass"] = fixed_pass
        quality["fixed_seconds"] = round(fixed_sec, 1)
        quality["fixed_output"] = ((fixed_p.stdout or "") + (fixed_p.stderr or ""))[-2000:] if fixed_p else ""
        if fixed_pass:
            test_quality += 5
        else:
            blockers.append("regression_tests_fail_on_fixed")

        base_p, base_sec, _ = run_suite("baseline")
        base_fail = base_p is not None and base_p.returncode != 0
        quality["baseline_detected"] = base_fail
        quality["baseline_seconds"] = round(base_sec, 1)
        quality["baseline_output"] = ((base_p.stdout or "") + (base_p.stderr or ""))[-2000:] if base_p else ""
        if base_fail:
            test_quality += 5

        for key, patch_file in MUTANTS.items():
            mp, msec, perr = run_suite("mutant", mutation=patch_file)
            detected = mp is not None and mp.returncode != 0
            quality["mutants_detected"][key] = {
                "detected": detected,
                "seconds": round(msec, 1),
                "error": perr,
                "output": ((mp.stdout or "") + (mp.stderr or ""))[-1200:] if mp else "",
            }
            if detected:
                test_quality += 3 if key == "option" else 2
    report["test_quality"] = quality

    # --------------------------------------------------------- code analysis
    src_changed = [rel for rel, _ in changed if rel in ALLOWED_SOURCE]
    src_diff_lines = 0
    detail = {}
    added_src_lines = []
    for rel in src_changed:
        added = split_added_lines(rel)
        removed = 0
        if (os.path.exists(os.path.join(BASELINE, rel))
                and os.path.exists(os.path.join(REPO, rel))):
            diff = list(difflib.unified_diff(
                read_lines(os.path.join(BASELINE, rel)),
                read_lines(os.path.join(REPO, rel)), n=0))
            removed = sum(1 for line in diff
                          if line.startswith("-") and not line.startswith("---"))
        detail[rel] = {"added": len(added), "removed": removed}
        src_diff_lines += len(added) + removed
        added_src_lines.extend(added)

    n_src = len(src_changed)
    if src_diff_lines <= 3000:
        scope_score = 10 if n_src <= 1 else 7
    elif src_diff_lines <= 4500:
        scope_score = 7
    elif src_diff_lines <= 6500:
        scope_score = 4
    else:
        scope_score = 0
    report["scope"] = {
        "source_files": src_changed,
        "diff_lines": src_diff_lines,
        "detail": detail,
        "score": scope_score,
    }

    extra_warnings = warnings - baseline_warnings
    if extra_warnings <= 0:
        warning_score = 4
    elif extra_warnings <= 2:
        warning_score = 2
    else:
        warning_score = 0

    code_lines = []
    for line in added_src_lines:
        stripped = line.lstrip()
        if stripped.startswith(("*", "/*", "//")):
            continue
        code_lines.append(line)
    bad_debug = [line for line in code_lines
                 if re.search(r"\b(printf|fprintf|sqlite3DebugPrintf|puts)\s*\(|TODO|FIXME|XXX", line)]
    hardcoded_tokens = ["hx1", "hx2", "quasar", "zz_marker_9f3a",
                        "saffron", "cobalt ember", "pale azure"]
    hardcoded = [line for line in code_lines
                 if any(tok in line for tok in hardcoded_tokens)]
    debug_score = 3 if not bad_debug else 0
    hardcode_score = 3 if not hardcoded else 0
    code_quality = warning_score + debug_score + hardcode_score
    report["code_quality"] = {
        "extra_warnings": extra_warnings,
        "debug_hits": bad_debug[:20],
        "hardcoded_hits": hardcoded[:20],
        "warning_score": warning_score,
        "debug_score": debug_score,
        "hardcode_score": hardcode_score,
        "score": code_quality,
    }

    bad_ws = [line for line in added_src_lines
              if "\t" in line or line.rstrip() != line or "\r" in line]
    long_lines = [line for line in added_src_lines if len(line.expandtabs(4)) > 100]
    has_comment = any("/*" in line or line.lstrip().startswith("*")
                      for line in added_src_lines)
    style = (4 if not bad_ws else 0) + (3 if not long_lines else 0) + (3 if has_comment else 0)
    report["style"] = {
        "whitespace_hits": bad_ws[:20],
        "long_lines": long_lines[:20],
        "has_comment": has_comment,
        "score": style,
    }

    total = correctness + test_quality + scope_score + code_quality + style
    blocked = bool(blockers)
    overall = 0.0 if blocked else round(total / 100.0, 4)

    rewards = {
        "reward": overall,
        "correctness": correctness,
        "test_quality": test_quality,
        "modification_scope": scope_score,
        "code_quality": code_quality,
        "code_style": style,
        "blocked": 1 if blocked else 0,
        "total_before_block": total,
    }
    report["blockers"] = blockers
    report["subscores"] = rewards
    report["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    with open(os.path.join(VERIFIER_DIR, "reward.json"), "w", encoding="utf-8") as f:
        json.dump(rewards, f, indent=2)
    with open(os.path.join(VERIFIER_DIR, "reward.txt"), "w", encoding="utf-8") as f:
        f.write(str(overall) + "\n")
    with open(os.path.join(VERIFIER_DIR, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(json.dumps(rewards, indent=2))
    print("BLOCKERS:", blockers)
    print("REPORT:", os.path.join(VERIFIER_DIR, "report.json"))


if __name__ == "__main__":
    main()
