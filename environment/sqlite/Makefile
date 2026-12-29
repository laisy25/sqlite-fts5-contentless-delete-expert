CC ?= gcc
CFLAGS ?= -O1 -g -DSQLITE_ENABLE_FTS5 -DSQLITE_THREADSAFE=0
LDLIBS = -lm -ldl -lpthread

.PHONY: all local asan clean

all: local

local: sqlite3-local
sqlite3-local: sqlite3.c shell.c sqlite3.h
	$(CC) $(CFLAGS) sqlite3.c shell.c -o $@ $(LDLIBS)

asan: sqlite3-asan
sqlite3-asan: sqlite3.c shell.c sqlite3.h
	$(CC) $(CFLAGS) -fsanitize=address -fno-omit-frame-pointer sqlite3.c shell.c -o $@ $(LDLIBS)

clean:
	rm -f sqlite3-local sqlite3-asan
