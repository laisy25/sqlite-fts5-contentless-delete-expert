.bail on
.mode list
.headers off
CREATE VIRTUAL TABLE ft USING fts5(a, content='', contentless_delete=1);
INSERT INTO ft(rowid, a) VALUES(1, 'amber birch'), (2, 'amber cedar');
DELETE FROM ft WHERE rowid = 1;
SELECT 'deleted-term', count(*) FROM ft WHERE ft MATCH 'birch';
SELECT 'remaining-term', group_concat(rowid) FROM (
  SELECT rowid FROM ft WHERE ft MATCH 'amber' ORDER BY rowid
);
INSERT INTO ft(ft) VALUES('integrity-check');
