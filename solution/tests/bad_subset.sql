.bail on
CREATE VIRTUAL TABLE b2 USING fts5(a, b, content='', contentless_delete=1);
INSERT INTO b2(rowid,a,b) VALUES(1,'alpha','beta');
UPDATE b2 SET a='gamma' WHERE rowid=1;
