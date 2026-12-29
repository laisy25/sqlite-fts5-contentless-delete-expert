FROM gcc:13-bookworm

ENV DEBIAN_FRONTEND=noninteractive

WORKDIR /app/sqlite

# Official SQLite 3.42.0 amalgamation, public domain. The base image already
# contains gcc, make, python3, patch and standard Unix tools, so the build
# needs no network.
COPY sqlite/ /app/sqlite/
COPY make_manifest.py /opt/make_manifest.py

# Keep an untouched copy of the shipped tree, record its hashes, and record
# the baseline warning count. The verifier uses these for scope checks and to
# run the solver's regression suite against the unmodified source.
RUN mkdir -p /opt/baseline \
    && cp -a /app/sqlite/. /opt/baseline/ \
    && python3 /opt/make_manifest.py /app/sqlite /opt/baseline_manifest.json \
    && (gcc -O1 -g -Wall -Wextra -fsanitize=address -DSQLITE_ENABLE_FTS5 \
            -DSQLITE_THREADSAFE=0 -c /opt/baseline/sqlite3.c \
            -o /tmp/base.o 2>/tmp/base_warn.txt; \
        grep -c "warning:" /tmp/base_warn.txt > /opt/baseline_warnings.txt || true) \
    && make local \
    && make asan

WORKDIR /app/sqlite
