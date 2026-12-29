.bail on
.mode list
.headers off
CREATE VIRTUAL TABLE t1 USING fts5(a, content='', contentless_delete=1);
INSERT INTO t1(rowid,a) VALUES(1,'amber birch'),(2,'amber cedar'),(3,'delta fern');
SELECT 'q1', group_concat(rowid) FROM (SELECT rowid FROM t1 WHERE t1 MATCH 'amber' ORDER BY rowid);
DELETE FROM t1 WHERE rowid=1;
SELECT 'q2', group_concat(rowid) FROM (SELECT rowid FROM t1 WHERE t1 MATCH 'birch' ORDER BY rowid);
SELECT 'q3', group_concat(rowid) FROM (SELECT rowid FROM t1 WHERE t1 MATCH 'amber' ORDER BY rowid);
UPDATE t1 SET a='gamma hazel' WHERE rowid=2;
SELECT 'q4', group_concat(rowid) FROM (SELECT rowid FROM t1 WHERE t1 MATCH 'cedar' ORDER BY rowid);
SELECT 'q5', group_concat(rowid) FROM (SELECT rowid FROM t1 WHERE t1 MATCH 'gamma' ORDER BY rowid);
INSERT OR REPLACE INTO t1(rowid,a) VALUES(3,'iota juniper');
SELECT 'q6', group_concat(rowid) FROM (SELECT rowid FROM t1 WHERE t1 MATCH 'fern' ORDER BY rowid);
SELECT 'q7', group_concat(rowid) FROM (SELECT rowid FROM t1 WHERE t1 MATCH 'iota' ORDER BY rowid);
INSERT INTO t1(t1) VALUES('integrity-check');
SELECT 'q8', count(*) FROM t1;
