/* Finta DLL J2534 per i test: un canale CAN che rimanda indietro i messaggi scritti
 * (come se un'altra centralina li avesse trasmessi). Compilata solo durante i test. */
#include <string.h>

typedef struct {
    unsigned long ProtocolID, RxStatus, TxFlags, Timestamp, DataSize, ExtraDataIndex;
    unsigned char Data[4128];
} PASSTHRU_MSG;

#define QMAX 64
static PASSTHRU_MSG queue[QMAX];
static int head = 0, tail = 0, opened = 0, connected = 0, filters = 0;
static unsigned long clock_us = 4294967000UL;  /* vicino al giro del contatore a 32 bit */
static char last_error[80] = "";

long PassThruOpen(void *name, unsigned long *dev) { if (opened) { strcpy(last_error, "in uso"); return 0x0E; } opened = 1; *dev = 7; return 0; }
long PassThruClose(unsigned long dev) { opened = 0; connected = 0; filters = 0; head = tail = 0; return 0; }
long PassThruConnect(unsigned long dev, unsigned long proto, unsigned long flags, unsigned long baud, unsigned long *ch) {
    if (dev != 7) return 0x1A;
    if (proto != 5) return 0x03;
    if (baud != 500000) { strcpy(last_error, "baud non valido"); return 0x19; }
    connected = 1; *ch = 3; return 0;
}
long PassThruDisconnect(unsigned long ch) { connected = 0; return 0; }
long PassThruStartMsgFilter(unsigned long ch, unsigned long type, PASSTHRU_MSG *mask, PASSTHRU_MSG *pattern,
                            PASSTHRU_MSG *fc, unsigned long *fid) {
    if (ch != 3 || type != 1 || !mask || !pattern || fc) return 0x04;
    *fid = ++filters; return 0;
}
long PassThruIoctl(unsigned long ch, unsigned long id, void *in, void *out) { if (id == 8) head = tail = 0; return 0; }
long PassThruWriteMsgs(unsigned long ch, PASSTHRU_MSG *msg, unsigned long *n, unsigned long timeout) {
    if (!connected) return 0x02;
    for (unsigned long i = 0; i < *n; i++) {
        PASSTHRU_MSG m = msg[i];
        if (m.DataSize < 4 || m.DataSize > 12) return 0x0A;
        /* eco "TX_DONE" da ignorare, poi il messaggio come se arrivasse dal bus */
        PASSTHRU_MSG echo = m; echo.RxStatus = 0x08; echo.Timestamp = clock_us;
        queue[tail] = echo; tail = (tail + 1) % QMAX;
        m.RxStatus = (m.TxFlags & 0x100) ? 0x100 : 0; clock_us += 1000; m.Timestamp = clock_us;
        queue[tail] = m; tail = (tail + 1) % QMAX;
    }
    return 0;
}
long PassThruReadMsgs(unsigned long ch, PASSTHRU_MSG *msg, unsigned long *n, unsigned long timeout) {
    if (!connected) return 0x02;
    if (head == tail) { *n = 0; return 0x10; }
    msg[0] = queue[head]; head = (head + 1) % QMAX; *n = 1; return 0;
}
long PassThruReadVersion(unsigned long dev, char *fw, char *dll, char *api) { strcpy(fw, "1.0"); strcpy(dll, "fake"); strcpy(api, "04.04"); return 0; }
long PassThruGetLastError(char *buf) { strcpy(buf, last_error); return 0; }
