/* AAPCS64 cooperative call boundary. Caller-saved registers need not be preserved; x18 untouched. */
.text
.p2align 2
.global srw_android_context_swap
.hidden srw_android_context_swap
.type srw_android_context_swap,%function
srw_android_context_swap:
    stp x19,x20,[x0,#0]
    stp x21,x22,[x0,#16]
    stp x23,x24,[x0,#32]
    stp x25,x26,[x0,#48]
    stp x27,x28,[x0,#64]
    stp x29,x30,[x0,#80]
    mov x9,sp
    str x9,[x0,#96]
    mrs x9,fpcr
    str x9,[x0,#104]
    mrs x9,fpsr
    str x9,[x0,#112]
    stp d8,d9,[x0,#128]
    stp d10,d11,[x0,#144]
    stp d12,d13,[x0,#160]
    stp d14,d15,[x0,#176]
    ldp x19,x20,[x1,#0]
    ldp x21,x22,[x1,#16]
    ldp x23,x24,[x1,#32]
    ldp x25,x26,[x1,#48]
    ldp x27,x28,[x1,#64]
    ldp x29,x30,[x1,#80]
    ldr x9,[x1,#96]
    mov sp,x9
    ldr x9,[x1,#104]
    msr fpcr,x9
    ldr x9,[x1,#112]
    msr fpsr,x9
    ldp d8,d9,[x1,#128]
    ldp d10,d11,[x1,#144]
    ldp d12,d13,[x1,#160]
    ldp d14,d15,[x1,#176]
    ret
.size srw_android_context_swap,.-srw_android_context_swap
.p2align 2
.global srw_android_fiber_bootstrap
.hidden srw_android_fiber_bootstrap
.type srw_android_fiber_bootstrap,%function
srw_android_fiber_bootstrap:
    mov x0,x19
    bl srw_android_fiber_start
    brk #0
.size srw_android_fiber_bootstrap,.-srw_android_fiber_bootstrap
.section .note.GNU-stack,"",%progbits
