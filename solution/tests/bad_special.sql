.bail on
CREATE VIRTUAL TABLE b3 USING fts5(a, content='', contentless_delete=1);
INSERT INTO b3(rowid,a) VALUES(1,'alpha');
INSERT INTO b3(b3,rowid,a) VALUES('delete',1,'alpha');
