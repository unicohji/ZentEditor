CC=gcc
CFLAGS=-fPIC -O2
LDFLAGS=-shared

libzentcore.so: core.c
	$(CC) $(CFLAGS) -o $@ $< $(LDFLAGS)

.PHONY: clean all
all: libzentcore.so

clean:
	rm -f libzentcore.so
