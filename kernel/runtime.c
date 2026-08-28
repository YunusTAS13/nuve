/* Nüve freestanding demo runtime: VGA text mode, libc yok. */
typedef unsigned short nv_u16;
typedef unsigned long nv_u32;

static volatile nv_u16* const VGA = (volatile nv_u16*)0xB8000;
static volatile unsigned char* const COM1 = (volatile unsigned char*)0x3F8;
static nv_u32 cursor = 0;
static int serial_ready = 0;

static void nv_serial_init(void) {
    if (serial_ready) return;
    COM1[1] = 0x00;
    COM1[3] = 0x80;
    COM1[0] = 0x03;
    COM1[1] = 0x00;
    COM1[3] = 0x03;
    COM1[2] = 0xC7;
    COM1[4] = 0x0B;
    serial_ready = 1;
}

static void nv_serial_char(char c) {
    nv_serial_init();
    COM1[0] = (unsigned char)c;
}

void nv_print(const char* text) {
    while (*text) {
        char c = *text++;
        nv_serial_char(c);
        if (c == '\n') {
            cursor = ((cursor / 80) + 1) * 80;
            continue;
        }
        if (cursor >= 80 * 25) cursor = 0;
        VGA[cursor++] = (nv_u16)(0x0F00 | (unsigned char)c);
    }
}

void nv_print_num(long value) {
    char buffer[24];
    unsigned long number;
    int index = 0;
    if (value < 0) {
        nv_print("-");
        number = (unsigned long)(-value);
    } else {
        number = (unsigned long)value;
    }
    if (number == 0) {
        nv_print("0");
        return;
    }
    while (number > 0) {
        buffer[index++] = (char)('0' + (number % 10));
        number /= 10;
    }
    while (index > 0) {
        char out[2] = {buffer[--index], 0};
        nv_print(out);
    }
}

void nv_halt(void) {
    for (;;) {
        __asm__ volatile("hlt");
    }
}

unsigned char nv_io_in8(long port) {
    unsigned char value;
    __asm__ volatile("inb %1, %0" : "=a"(value) : "Nd"((unsigned short)port));
    return value;
}

void nv_io_out8(long port, unsigned char value) {
    __asm__ volatile("outb %0, %1" : : "a"(value), "Nd"((unsigned short)port));
}

unsigned char nv_mem_read8(long address) {
    return *(volatile unsigned char*)address;
}

void nv_mem_write8(long address, unsigned char value) {
    *(volatile unsigned char*)address = value;
}

static volatile unsigned char* const FRAMEBUFFER = (volatile unsigned char*)0xA0000;

/* Sadece ROM/RAM üzerinde çalışan 5x7 bitmap font. A-Z ve 0-9. */
static const unsigned char FONT[36][5] = {
    {0x7E,0x09,0x09,0x09,0x7E}, {0x7F,0x49,0x49,0x49,0x36},
    {0x3E,0x41,0x41,0x41,0x22}, {0x7F,0x41,0x41,0x22,0x1C},
    {0x7F,0x49,0x49,0x49,0x41}, {0x7F,0x09,0x09,0x09,0x01},
    {0x3E,0x41,0x49,0x49,0x7A}, {0x7F,0x08,0x08,0x08,0x7F},
    {0x00,0x41,0x7F,0x41,0x00}, {0x20,0x40,0x41,0x3F,0x01},
    {0x7F,0x08,0x14,0x22,0x41}, {0x7F,0x40,0x40,0x40,0x40},
    {0x7F,0x02,0x04,0x02,0x7F}, {0x7F,0x04,0x08,0x10,0x7F},
    {0x3E,0x41,0x41,0x41,0x3E}, {0x7F,0x09,0x09,0x09,0x06},
    {0x3E,0x41,0x51,0x21,0x5E}, {0x7F,0x09,0x19,0x29,0x46},
    {0x46,0x49,0x49,0x49,0x31}, {0x01,0x01,0x7F,0x01,0x01},
    {0x3F,0x40,0x40,0x40,0x3F}, {0x1F,0x20,0x40,0x20,0x1F},
    {0x7F,0x20,0x18,0x20,0x7F}, {0x63,0x14,0x08,0x14,0x63},
    {0x07,0x08,0x70,0x08,0x07}, {0x61,0x51,0x49,0x45,0x43},
    {0x3E,0x45,0x49,0x51,0x3E}, {0x00,0x42,0x7F,0x40,0x00},
    {0x62,0x51,0x49,0x49,0x46}, {0x22,0x41,0x49,0x49,0x36},
    {0x18,0x14,0x12,0x7F,0x10}, {0x2F,0x49,0x49,0x49,0x31},
    {0x3C,0x4A,0x49,0x49,0x30}, {0x01,0x71,0x09,0x05,0x03},
    {0x36,0x49,0x49,0x49,0x36}, {0x06,0x49,0x49,0x29,0x1E}
};

void nv_gui_clear(long color) {
    unsigned long index;
    unsigned char shade = (unsigned char)color;
    for (index = 0; index < 320 * 200; index++) FRAMEBUFFER[index] = shade;
}

void nv_gui_pixel(long x, long y, long color) {
    if (x < 0 || x >= 320 || y < 0 || y >= 200) return;
    FRAMEBUFFER[y * 320 + x] = (unsigned char)color;
}

void nv_gui_rect(long x, long y, long width, long height, long color) {
    long row;
    long column;
    for (row = 0; row < height; row++) {
        for (column = 0; column < width; column++) {
            nv_gui_pixel(x + column, y + row, color);
        }
    }
}

void nv_gui_text(long x, long y, const char* text, long color) {
    long cursor_x = x;
    while (*text) {
        char character = *text++;
        int glyph = -1;
        int column;
        int row;
        if (character >= 'A' && character <= 'Z') glyph = character - 'A';
        else if (character >= '0' && character <= '9') glyph = 26 + character - '0';
        if (character == ' ') {
            cursor_x += 6;
            continue;
        }
        if (glyph >= 0) {
            for (column = 0; column < 5; column++) {
                for (row = 0; row < 7; row++) {
                    if ((FONT[glyph][column] >> row) & 1) nv_gui_pixel(cursor_x + column, y + row, color);
                }
            }
        }
        cursor_x += 6;
    }
}
