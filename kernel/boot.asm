; Nüve demo boot sector: BIOS -> 32-bit protected mode -> kernel_main.
bits 16
org 0x7c00

start:
    cli
    xor ax, ax
    mov ds, ax
    mov es, ax
    mov ss, ax
    mov sp, 0x7c00

    mov [boot_drive], dl
    mov dl, [boot_drive]
    mov si, disk_address_packet
    mov ah, 0x42
    int 0x13
    jc disk_error

    ; VGA mode 13h: 320x200, 256 renk, framebuffer A000:0000.
    mov ax, 0x0013
    int 0x10

    lgdt [gdt_descriptor]
    mov eax, cr0
    or eax, 1
    mov cr0, eax
    jmp 0x08:protected_mode

disk_error:
    mov si, disk_error_message
.print:
    lodsb
    test al, al
    jz .halt
    mov ah, 0x0e
    int 0x10
    jmp .print
.halt:
    cli
    hlt
    jmp .halt

bits 32
protected_mode:
    mov ax, 0x10
    mov ds, ax
    mov es, ax
    mov ss, ax
    mov esp, 0x90000
    mov eax, 0x10000
    call eax
.kernel_halt:
    cli
    hlt
    jmp .kernel_halt

bits 16
boot_drive db 0
disk_error_message db "NUVE DISK ERROR", 0

; INT 13h extensions: kernel sectors, destination 1000:0000, LBA 1.
disk_address_packet:
    db 0x10, 0x00
    dw KERNEL_SECTORS
    dw 0x0000
    dw 0x1000
    dq 0x0000000000000001

gdt_start:
    dq 0x0000000000000000
    dq 0x00cf9a000000ffff
    dq 0x00cf92000000ffff
gdt_end:
gdt_descriptor:
    dw gdt_end - gdt_start - 1
    dd gdt_start

times 510 - ($ - $$) db 0
dw 0xaa55
