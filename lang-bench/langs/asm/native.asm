; Hand-written x86-64 Linux NASM implementation of the exact same 5 benchmark kernels
; Pure syscalls (zero libc, zero external dependencies). Build:
;   nasm -f elf64 native.asm -o native.o && ld -static -o asm_native native.o

default rel
bits 64

section .rodata
align 8
scale_inv256: dq 0.00390625
scale_65536:  dq 65536.0
align 4
chacha_init:
    dd 0x61707865, 0x3320646e, 0x79622d32, 0x6b206574
    dd 0x03020100, 0x07060504, 0x0b0a0908, 0x0f0e0d0c
    dd 0x13121110, 0x17161514, 0x1b1a1918, 0x1f1e1d1c
    dd 0x00000000, 0x09000000, 0x4a000000, 0x00000000

section .bss
align 16
scratch: resb 12 * 1024 * 1024
times_arr: resq 1024
out_buf: resb 32768
ts_buf: resq 2

section .text
global _start

; ------------------------------------------------------------
; Helper: parse_u64(rdi = char* s) -> rax
; ------------------------------------------------------------
parse_u64:
    xor eax, eax
.loop:
    movzx ecx, byte [rdi]
    sub ecx, '0'
    cmp ecx, 9
    ja .done
    imul rax, rax, 10
    add rax, rcx
    inc rdi
    jmp .loop
.done:
    ret

; ------------------------------------------------------------
; Helper: fmt_u64(rdi = u64 val, rsi = dst) -> rax = new dst
; ------------------------------------------------------------
fmt_u64:
    sub rsp, 32
    mov rax, rdi
    lea rcx, [rsp + 31]
    mov r8, rcx
    mov r9, 10
    test rax, rax
    jnz .div_loop
    mov byte [rsi], '0'
    inc rsi
    mov rax, rsi
    add rsp, 32
    ret
.div_loop:
    xor edx, edx
    div r9
    add dl, '0'
    dec rcx
    mov [rcx], dl
    test rax, rax
    jnz .div_loop
.copy:
    cmp rcx, r8
    je .done
    mov al, [rcx]
    mov [rsi], al
    inc rcx
    inc rsi
    jmp .copy
.done:
    mov rax, rsi
    add rsp, 32
    ret

; ------------------------------------------------------------
; Helper: now_ns() -> rax
; ------------------------------------------------------------
now_ns:
    mov eax, 228          ; SYS_clock_gettime
    mov edi, 1            ; CLOCK_MONOTONIC
    lea rsi, [ts_buf]
    syscall
    mov rax, [ts_buf]
    imul rax, rax, 1000000000
    add rax, [ts_buf + 8]
    ret

; ------------------------------------------------------------
; 1. bench_sieve(rdi = n) -> rax = sum
; ------------------------------------------------------------
bench_sieve:
    push rbx
    push r12
    mov r12, rdi          ; n
    ; zero scratch[0..n]
    lea rdi, [scratch]
    lea rcx, [r12 + 1]
    xor eax, eax
    rep stosb

    lea rbx, [scratch]
    mov rcx, 2            ; p = 2
.p_loop:
    mov rax, rcx
    imul rax, rcx
    cmp rax, r12
    jg .p_done
    cmp byte [rbx + rcx], 0
    jne .p_next
    ; m = p*p; while m <= n: scratch[m]=1; m+=p
.m_loop:
    mov byte [rbx + rax], 1
    add rax, rcx
    cmp rax, r12
    jle .m_loop
.p_next:
    inc rcx
    jmp .p_loop
.p_done:
    xor eax, eax          ; sum = 0
    mov rcx, 2
.sum_loop:
    cmp rcx, r12
    jg .sum_done
    cmp byte [rbx + rcx], 0
    jne .sum_next
    add rax, rcx
.sum_next:
    inc rcx
    jmp .sum_loop
.sum_done:
    pop r12
    pop rbx
    ret

; ------------------------------------------------------------
; 2. bench_matmul(rdi = n) -> rax = checksum
; ------------------------------------------------------------
bench_matmul:
    push rbx
    push r12
    push r13
    push r14
    push r15

    mov r12, rdi          ; n
    mov r13, r12
    imul r13, r12         ; nn = n * n
    mov rax, r13
    shl rax, 3            ; nn * 8
    lea r14, [scratch]    ; a
    lea r15, [r14 + rax]  ; b
    lea rbx, [r15 + rax]  ; c

    movsd xmm4, [scale_inv256]
    xorpd xmm5, xmm5

    ; init a, b, c
    xor r8, r8            ; i = 0
.init_i:
    cmp r8, r12
    jge .init_done
    mov r10, r8
    imul r10, r12         ; row = i * n
    xor r9, r9            ; j = 0
.init_j:
    cmp r9, r12
    jge .init_i_next
    mov r11, r10
    add r11, r9           ; idx = row + j

    ; a[idx] = ((i*131 + j*17) & 255) * 0.00390625
    imul rax, r8, 131
    imul rcx, r9, 17
    add rax, rcx
    and eax, 255
    cvtsi2sd xmm0, eax
    mulsd xmm0, xmm4
    movsd [r14 + r11*8], xmm0

    ; b[idx] = ((i*19 + j*97) & 255) * 0.00390625
    imul rax, r8, 19
    imul rcx, r9, 97
    add rax, rcx
    and eax, 255
    cvtsi2sd xmm0, eax
    mulsd xmm0, xmm4
    movsd [r15 + r11*8], xmm0

    movsd [rbx + r11*8], xmm5
    inc r9
    jmp .init_j
.init_i_next:
    inc r8
    jmp .init_i
.init_done:

    ; multiply i-k-j
    xor r8, r8            ; i = 0
.mul_i:
    cmp r8, r12
    jge .mul_done
    mov r10, r8
    imul r10, r12         ; irow
    shl r10, 3            ; irow * 8
    lea rsi, [rbx + r10]  ; &c[irow]
    xor r9, r9            ; k = 0
.mul_k:
    cmp r9, r12
    jge .mul_i_next
    lea rax, [r14 + r10]
    movsd xmm0, [rax + r9*8] ; aik = a[irow + k]
    mov r11, r9
    imul r11, r12
    shl r11, 3
    lea rdi, [r15 + r11]  ; &b[krow]
    xor rcx, rcx          ; j = 0
.mul_j:
    cmp rcx, r12
    jge .mul_k_next
    movsd xmm1, [rdi + rcx*8]
    mulsd xmm1, xmm0
    addsd xmm1, [rsi + rcx*8]
    movsd [rsi + rcx*8], xmm1
    inc rcx
    jmp .mul_j
.mul_k_next:
    inc r9
    jmp .mul_k
.mul_i_next:
    inc r8
    jmp .mul_i
.mul_done:

    ; checksum
    xorpd xmm0, xmm0
    xor rcx, rcx
.sum_c:
    cmp rcx, r13
    jge .sum_c_done
    addsd xmm0, [rbx + rcx*8]
    inc rcx
    jmp .sum_c
.sum_c_done:
    mulsd xmm0, [scale_65536]
    cvttsd2si rax, xmm0

    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

; ------------------------------------------------------------
; 3. qsort_u32(rdi = u32* arr, rsi = lo, rdx = hi)
; ------------------------------------------------------------
qsort_u32:
    push rbx
    push r12
    push r13
    push r14
    push r15
    mov r12, rdi          ; arr
    mov r13, rsi          ; lo
    mov r14, rdx          ; hi
.while_lo_hi:
    cmp r13, r14
    jge .ret

    ; mid = lo + ((hi - lo) >> 1)
    mov rax, r14
    sub rax, r13
    shr rax, 1
    add rax, r13          ; mid

    ; median-of-3
    mov ecx, [r12 + r13*4] ; arr[lo]
    mov edx, [r12 + rax*4] ; arr[mid]
    cmp edx, ecx
    jae .m1
    mov [r12 + r13*4], edx
    mov [r12 + rax*4], ecx
    mov ecx, edx
.m1:
    mov edx, [r12 + r14*4] ; arr[hi]
    cmp edx, ecx
    jae .m2
    mov [r12 + r13*4], edx
    mov [r12 + r14*4], ecx
.m2:
    mov ecx, [r12 + rax*4] ; arr[mid]
    mov edx, [r12 + r14*4] ; arr[hi]
    cmp edx, ecx
    jae .m3
    mov [r12 + rax*4], edx
    mov [r12 + r14*4], ecx
    mov ecx, edx
.m3:
    mov r15d, ecx         ; pivot = arr[mid]
    mov r8, r13           ; i = lo
    mov r9, r14           ; j = hi

.part_loop:
.inc_i:
    cmp dword [r12 + r8*4], r15d
    jae .dec_j
    inc r8
    jmp .inc_i
.dec_j:
    cmp dword [r12 + r9*4], r15d
    jbe .check_ij
    dec r9
    jmp .dec_j
.check_ij:
    cmp r8, r9
    jge .part_done
    mov eax, [r12 + r8*4]
    mov edx, [r12 + r9*4]
    mov [r12 + r8*4], edx
    mov [r12 + r9*4], eax
    inc r8
    dec r9
    jmp .part_loop

.part_done:
    ; if j - lo < hi - j
    mov rax, r9
    sub rax, r13
    mov rcx, r14
    sub rcx, r9
    cmp rax, rcx
    jge .right_smaller

    ; left smaller
    cmp r13, r9
    jge .skip_left
    mov rdi, r12
    mov rsi, r13
    mov rdx, r9
    push r9
    call qsort_u32
    pop r9
.skip_left:
    lea r13, [r9 + 1]
    jmp .while_lo_hi

.right_smaller:
    lea rax, [r9 + 1]
    cmp rax, r14
    jge .skip_right
    mov rdi, r12
    mov rsi, rax
    mov rdx, r14
    push r9
    call qsort_u32
    pop r9
.skip_right:
    mov r14, r9
    jmp .while_lo_hi

.ret:
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

bench_quicksort:
    push rbx
    push r12
    mov r12, rdi          ; n
    lea rbx, [scratch]
    mov eax, 0x12345678   ; state
    xor rcx, rcx
.fill_loop:
    cmp rcx, r12
    jge .fill_done
    mov edx, eax
    shl edx, 13
    xor eax, edx
    mov edx, eax
    shr edx, 17
    xor eax, edx
    mov edx, eax
    shl edx, 5
    xor eax, edx
    mov [rbx + rcx*4], eax
    inc rcx
    jmp .fill_loop
.fill_done:
    cmp r12, 1
    jle .after_sort
    mov rdi, rbx
    xor esi, esi
    lea rdx, [r12 - 1]
    call qsort_u32
.after_sort:
    mov eax, 2166136261   ; h
    xor rcx, rcx
    xor r8d, r8d          ; prev
.chk_loop:
    cmp rcx, r12
    jge .chk_done
    mov edx, [rbx + rcx*4]
    test rcx, rcx
    jz .chk_ok
    cmp r8d, edx
    jbe .chk_ok
    xor eax, eax
    pop r12
    pop rbx
    ret
.chk_ok:
    mov r8d, edx
    xor eax, edx
    imul eax, eax, 16777619
    inc rcx
    jmp .chk_loop
.chk_done:
    mov eax, eax          ; zero-extend u32 to u64
    pop r12
    pop rbx
    ret

; ------------------------------------------------------------
; 4. solve_nqueens(edi=all_mask, esi=cols, edx=d1, ecx=d2) -> rax
; ------------------------------------------------------------
solve_nqueens:
    cmp esi, edi
    jne .recurse
    mov eax, 1
    ret
.recurse:
    push rbx
    push r12
    push r13
    push r14
    push r15

    mov r12d, edi         ; all_mask
    mov r13d, esi         ; cols
    mov r14d, edx         ; d1
    mov r15d, ecx         ; d2

    mov eax, esi
    or eax, edx
    or eax, ecx
    not eax
    and eax, edi          ; avail
    mov ebx, eax
    xor r8d, r8d          ; count (use stack since r8 is caller-saved)
    push r8               ; [rsp] = count = 0

.loop:
    test ebx, ebx
    jz .done
    mov eax, ebx
    neg eax
    and eax, ebx          ; bit = avail & -avail
    lea ecx, [ebx - 1]
    and ebx, ecx          ; avail &= avail - 1

    mov edi, r12d
    mov esi, r13d
    or esi, eax
    mov edx, r14d
    or edx, eax
    shl edx, 1
    mov ecx, r15d
    or ecx, eax
    shr ecx, 1
    call solve_nqueens
    add [rsp], rax
    jmp .loop

.done:
    pop rax
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

bench_nqueens:
    mov ecx, edi
    mov edi, 1
    shl edi, cl
    dec edi               ; all_mask = (1 << n) - 1
    xor esi, esi
    xor edx, edx
    xor ecx, ecx
    jmp solve_nqueens

; ------------------------------------------------------------
; 5. bench_chacha20(rdi = n_blocks) -> rax = acc
; ------------------------------------------------------------
%macro QR 4
    add %1, %2
    xor %4, %1
    rol %4, 16
    add %3, %4
    xor %2, %3
    rol %2, 12
    add %1, %2
    xor %4, %1
    rol %4, 8
    add %3, %4
    xor %2, %3
    rol %2, 7
%endmacro

bench_chacha20:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, 88           ; [rsp+0..63] = x[0..15], [rsp+64] = blk, [rsp+72] = n_blocks, [rsp+80] = acc

    mov [rsp + 72], rdi   ; n_blocks
    mov dword [rsp + 80], 0 ; acc = 0
    mov dword [rsp + 64], 0 ; blk = 0

.blk_loop:
    mov eax, [rsp + 64]
    cmp rax, [rsp + 72]
    jge .blk_done

    ; Load state into registers/stack
    lea rbx, [chacha_init]
    mov eax,  [rbx + 0]
    mov ecx,  [rbx + 4]
    mov edx,  [rbx + 8]
    mov esi,  [rbx + 12]
    mov edi,  [rbx + 16]
    mov r8d,  [rbx + 20]
    mov r9d,  [rbx + 24]
    mov r10d, [rbx + 28]
    mov r11d, [rbx + 32]
    mov r12d, [rbx + 36]
    mov r13d, [rbx + 40]
    mov r14d, [rbx + 44]
    mov r15d, [rsp + 64]  ; x12 = blk
    mov ebp,  [rbx + 52]  ; x13
    mov [rsp + 56], dword 0x4a000000 ; x14
    mov [rsp + 60], dword 0          ; x15

    mov dword [rsp + 68], 10 ; r = 10
.rnd_loop:
    ; Store x0..x15? Keep 14 in regs, spill x14/x15 to [rsp+56]/[rsp+60]
    ; Col 0: x0(eax), x4(edi), x8(r11d), x12(r15d)
    QR eax, edi, r11d, r15d
    ; Col 1: x1(ecx), x5(r8d), x9(r12d), x13(ebp)
    QR ecx, r8d, r12d, ebp
    ; Col 2: x2(edx), x6(r9d), x10(r13d), x14([rsp+56]) -> use ebx as temp
    mov ebx, [rsp + 56]
    QR edx, r9d, r13d, ebx
    mov [rsp + 56], ebx
    ; Col 3: x3(esi), x7(r10d), x11(r14d), x15([rsp+60])
    mov ebx, [rsp + 60]
    QR esi, r10d, r14d, ebx
    mov [rsp + 60], ebx

    ; Diag 0: x0(eax), x5(r8d), x10(r13d), x15([rsp+60])
    mov ebx, [rsp + 60]
    QR eax, r8d, r13d, ebx
    mov [rsp + 60], ebx
    ; Diag 1: x1(ecx), x6(r9d), x11(r14d), x12(r15d)
    QR ecx, r9d, r14d, r15d
    ; Diag 2: x2(edx), x7(r10d), x8(r11d), x13(ebp)
    QR edx, r10d, r11d, ebp
    ; Diag 3: x3(esi), x4(edi), x9(r12d), x14([rsp+56])
    mov ebx, [rsp + 56]
    QR esi, edi, r12d, ebx
    mov [rsp + 56], ebx

    dec dword [rsp + 68]
    jnz .rnd_loop

    ; Store final x[0..15] to [rsp+0..63] and add init
    lea rbx, [chacha_init]
    add eax,  [rbx + 0]
    add ecx,  [rbx + 4]
    add edx,  [rbx + 8]
    add esi,  [rbx + 12]
    add edi,  [rbx + 16]
    add r8d,  [rbx + 20]
    add r9d,  [rbx + 24]
    add r10d, [rbx + 28]
    add r11d, [rbx + 32]
    add r12d, [rbx + 36]
    add r13d, [rbx + 40]
    add r14d, [rbx + 44]
    add r15d, [rsp + 64]
    add ebp,  [rbx + 52]
    mov [rsp + 0],  eax
    mov [rsp + 4],  ecx
    mov [rsp + 8],  edx
    mov [rsp + 12], esi
    mov [rsp + 16], edi
    mov [rsp + 20], r8d
    mov [rsp + 24], r9d
    mov [rsp + 28], r10d
    mov [rsp + 32], r11d
    mov [rsp + 36], r12d
    mov [rsp + 40], r13d
    mov [rsp + 44], r14d
    mov [rsp + 48], r15d
    mov [rsp + 52], ebp
    add dword [rsp + 56], 0x4a000000
    ; x15 + 0 = x15

    mov eax, [rsp + 80]   ; acc
    xor ecx, ecx
.mix_loop:
    rol eax, 5
    xor eax, [rsp + rcx*4]
    add eax, 0x9e3779b9
    inc rcx
    cmp rcx, 16
    jl .mix_loop
    mov [rsp + 80], eax

    inc dword [rsp + 64]
    jmp .blk_loop

.blk_done:
    mov eax, [rsp + 80]   ; zero-extended u32 -> u64
    add rsp, 88
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret

; ------------------------------------------------------------
; Entry point: _start
; Stack on Linux x86-64: [rsp]=argc, [rsp+8]=argv[0], [rsp+16]=argv[1]...
; ------------------------------------------------------------
_start:
    mov rbx, [rsp]        ; argc
    cmp rbx, 5
    jl .exit_err

    mov r12, [rsp + 16]   ; argv[1] = bench name
    mov rdi, [rsp + 24]   ; argv[2] = n
    call parse_u64
    mov r13, rax          ; n
    mov rdi, [rsp + 32]   ; argv[3] = warmup
    call parse_u64
    mov r14, rax          ; warmup
    mov rdi, [rsp + 40]   ; argv[4] = runs
    call parse_u64
    mov r15, rax          ; runs

    ; Dispatch by first character of bench name:
    ; 's'=sieve, 'm'=matmul, 'q'=quicksort, 'n'=nqueens, 'c'=chacha20
    movzx eax, byte [r12]
    lea rbp, [bench_sieve]
    cmp al, 's'
    je .dispatch_ok
    lea rbp, [bench_matmul]
    cmp al, 'm'
    je .dispatch_ok
    lea rbp, [bench_quicksort]
    cmp al, 'q'
    je .dispatch_ok
    lea rbp, [bench_nqueens]
    cmp al, 'n'
    je .dispatch_ok
    lea rbp, [bench_chacha20]
    cmp al, 'c'
    je .dispatch_ok
    jmp .exit_err2

.dispatch_ok:
    ; Warmup loop
    xor rbx, rbx
.warm_loop:
    cmp rbx, r14
    jge .warm_done
    mov rdi, r13
    call rbp
    inc rbx
    jmp .warm_loop
.warm_done:

    ; Timed runs
    xor rbx, rbx
    xor r12, r12          ; checksum
.run_loop:
    cmp rbx, r15
    jge .run_done
    call now_ns
    push rax
    mov rdi, r13
    call rbp
    mov r12, rax          ; checksum
    call now_ns
    pop rcx
    sub rax, rcx
    lea rdx, [times_arr]
    mov [rdx + rbx*8], rax
    inc rbx
    jmp .run_loop
.run_done:

    ; Format output: "<checksum> <t0> <t1> ...\n"
    lea rsi, [out_buf]
    mov rdi, r12
    call fmt_u64
    mov rsi, rax

    xor rbx, rbx
.fmt_loop:
    cmp rbx, r15
    jge .fmt_done
    mov byte [rsi], ' '
    inc rsi
    lea rdx, [times_arr]
    mov rdi, [rdx + rbx*8]
    call fmt_u64
    mov rsi, rax
    inc rbx
    jmp .fmt_loop
.fmt_done:
    mov byte [rsi], 10    ; '\n'
    inc rsi

    ; write(1, out_buf, len)
    lea rdx, [out_buf]
    sub rsi, rdx          ; len
    mov rdx, rsi
    lea rsi, [out_buf]
    mov edi, 1
    mov eax, 1            ; SYS_write
    syscall

    ; exit(0)
    xor edi, edi
    mov eax, 60           ; SYS_exit
    syscall

.exit_err:
    mov edi, 1
    mov eax, 60
    syscall
.exit_err2:
    mov edi, 2
    mov eax, 60
    syscall
