/* Run with the same AArch64 backend under Linux/QEMU; not Android runtime proof. */
#include "psx_fiber.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <setjmp.h>
#include <signal.h>
#include <unistd.h>
#include <sys/wait.h>
#include <pthread.h>
static psx_fiber_t main_fiber,child[2];
static int counts[2],request_jump;
static jmp_buf owner_jump;
extern int test_saved_registers(psx_fiber_t);
static uint64_t fpcr(void) { uint64_t v;__asm__ volatile("mrs %0,fpcr":"=r"(v));return v; }
static uint64_t fpsr(void) { uint64_t v;__asm__ volatile("mrs %0,fpsr":"=r"(v));return v; }
static void setfp(uint64_t c,uint64_t s) { __asm__ volatile("msr fpcr,%0\nmsr fpsr,%1"::"r"(c),"r"(s)); }
__attribute__((noinline)) static void nested(int id,int depth) {
 volatile uint64_t local[16];for(int i=0;i<16;i++)local[i]=(uint64_t)(1000*id+100*depth+i);
 if(depth) nested(id,depth-1);
 else for(int k=0;k<8;k++) {
  assert(psx_fiber_current()==child[id]);uint64_t c=(uint64_t)(id+1)<<22,s=(uint64_t)1<<id;setfp(c,s);counts[id]++;
  assert(test_saved_registers(main_fiber)==0);assert(fpcr()==c&&fpsr()==s);
 }
 for(int i=0;i<16;i++)assert(local[i]==(uint64_t)(1000*id+100*depth+i));
}
static void entry(void* arg) { int id=(int)(uintptr_t)arg;assert(fpcr()==0&&fpsr()==0);nested(id,6);counts[id]=99;psx_fiber_switch(main_fiber);assert(0); }
static void jump_entry(void* arg) { (void)arg;request_jump=1;psx_fiber_switch(main_fiber);assert(0); }
static void* wrong_thread(void* f) {assert(psx_fiber_convert_thread());psx_fiber_switch(f);return NULL;}
int main(void) {
 main_fiber=psx_fiber_convert_thread();assert(main_fiber&&psx_fiber_convert_thread()==main_fiber);
 assert(!psx_fiber_create(SIZE_MAX,entry,0));assert(!psx_fiber_create(16384,NULL,0));psx_fiber_switch(NULL);psx_fiber_switch(main_fiber);
 uint64_t oldc=fpcr(),olds=fpsr();setfp(0,0);
 for(int i=0;i<2;i++){child[i]=psx_fiber_create(32769,entry,(void*)(uintptr_t)i);assert(child[i]);}
 for(int k=0;k<8;k++)for(int i=0;i<2;i++){assert(test_saved_registers(child[i])==0);assert(counts[i]==k+1);assert(psx_fiber_current()==main_fiber);assert(fpcr()==0&&fpsr()==0);}
 for(int i=0;i<2;i++){psx_fiber_switch(child[i]);assert(counts[i]==99);psx_fiber_destroy(child[i]);}
 psx_fiber_t j=psx_fiber_create(32768,jump_entry,NULL);assert(j);
 if(setjmp(owner_jump)==0){psx_fiber_switch(j);assert(request_jump&&psx_fiber_current()==main_fiber);longjmp(owner_jump,7);}
 else assert(psx_fiber_current()==main_fiber);
 psx_fiber_destroy(j);
 psx_fiber_t f=psx_fiber_create(32768,entry,0);assert(f);pid_t pid=fork();assert(pid>=0);
 if(!pid){pthread_t t;assert(pthread_create(&t,NULL,wrong_thread,f)==0);pthread_join(t,NULL);_exit(0);}
 int status;assert(waitpid(pid,&status,0)==pid);assert(WIFSIGNALED(status)&&WTERMSIG(status)==SIGABRT);psx_fiber_destroy(f);
 setfp(oldc,olds);puts("PASS: separate nested stacks, x19-x30/SP/d8-d15, FPCR/FPSR, ownership, owner-stack longjmp");return 0;
}
