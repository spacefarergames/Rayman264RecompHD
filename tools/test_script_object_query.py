"""Compile and run the regenerated object-query function against null/valid operands."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
s=(ROOT/'RecompiledFuncs/funcs_27.c').read_text();start=s.index('RECOMP_FUNC void func_80055650(');end=s.index('RECOMP_FUNC void ',start+20)
body=s[start:end]
harness=r'''
#include "recomp.h"
#include <stdio.h>
#include <string.h>
static int null_query;
void func_80045440(uint8_t* rdram,recomp_context* ctx) {
 MEM_W(0,ctx->r6)=null_query?0:(int32_t)0x80000200;
 ctx->r2=(int64_t)(int32_t)0x805e7f70;
}
void func_800372A0(uint8_t* rdram,recomp_context* ctx) {ctx->r2=ctx->r4?MEM_W(8,ctx->r4):0;}
'''+body+r'''
int main(void) {
 static uint8_t rdram[65536];
 for(int missing=0;missing<2;++missing) {
  memset(rdram,0,sizeof(rdram));recomp_context c={0};null_query=missing;
  c.r29=(int64_t)(int32_t)0x8000f000;c.r6=(int64_t)(int32_t)0x80000100;
  c.r16=123;c.r17=456;c.r31=789;
  MEM_W(4,(int64_t)(int32_t)0x80000200)=(int32_t)0x80000300;
  MEM_W(8,(int64_t)(int32_t)0x80000300)=(int32_t)0x80000400;
  func_80055650(rdram,&c);
  assert(c.r29==(int64_t)(int32_t)0x8000f000 && c.r16==123 && c.r17==456 && c.r31==789);
  assert(c.r2==(int64_t)(int32_t)0x805e7f70);
  assert(MEM_W(0,(int64_t)(int32_t)0x80000100)==(missing?0:(int32_t)0x80000400));
 }
 puts("Script object query PASS: NoPerso and valid object preserve continuation, outputs and callee registers");
}
'''
(ROOT/'build/test-script-object-query.c').write_text(harness)
cmd=r'''@echo off
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\Llvm\x64\bin\clang-cl.exe" /nologo /TC /Ilib/N64ModernRuntime/N64Recomp/include build/test-script-object-query.c /Fe:build/test-script-object-query.exe /Fo:build/test-script-object-query.obj
if errorlevel 1 exit /b 1
build\test-script-object-query.exe
'''
(ROOT/r'build\test-script-object-query.cmd').write_text(cmd)
subprocess.run(['cmd','/c',r'build\test-script-object-query.cmd'],cwd=ROOT,check=True)
