#!/usr/bin/env python3
"""Compile the actual upstream or patched dts_tick with controlled boundaries."""
from pathlib import Path
import subprocess,sys,tempfile
source=Path(sys.argv[1]).read_text()
start=source.index('static void dts_tick(void) {'); end=source.index('\n}\n',start)+3
prefix=r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <strings.h>
#include <stdlib.h>
typedef struct {int idx,channels;char codec[16],lang[8];} VidTrack;
typedef struct {char codec[16];} MkvAudio;
static struct {int isTrailer,autoAudDone,curAud; struct {int conv,dvTried,gaveUp,nbad,switches,said;double hidAt,playAt;char bad[4][16];} dts;} P;
static void *mkv; static int mode, kind, playable, alt, conversion_succeeds, unsupported, convert_calls, select_calls, selected, convert_idx, learned;
static int video_audio_current(void){return 0;}
static int video_audio_unsupported(void){return unsupported;}
static int best_dts_mode(void){return mode;}
static int best_tv_lacks_dts(void){return 0;}
static int mkv_listed(void *p){return 0;}
static int video_state(void){return 1;}
#define VID_PLAYING 1
static int mkv_audio_tracks(void *p,MkvAudio *m,int n){return 0;}
static int aud_kind(const char *s){return strstr(s,"dts")?1:strstr(s,"truehd")?2:0;}
static int aud_bad(VidTrack *t){return (aud_kind(t->codec)==1 && (mode==1 || !playable)) || aud_kind(t->codec)==2;}
static int aud_list(VidTrack *ts,int n){ts[0]=(VidTrack){0,8,"dts","deu"}; if(kind==2) strcpy(ts[0].codec,"truehd"); if(kind==0) strcpy(ts[0].codec,"ac3"); ts[1]=(VidTrack){1,6,"ac3","eng"};return alt?2:1;}
static int best_learned(const char *s){return learned;}
static void best_learn(const char *s,int v){learned=v;}
static double now_(void){return 4;}
static int dv7_convert(const char *s){return 0;}
static void dts_conv_tick(void){}
static int dts_convert(int i,const char *why){convert_calls++;convert_idx=i;return conversion_succeeds;}
static const char *aud_want(void){return "deu";}
static int lang_match(const char *a,const char *b){return !strcasecmp(a,b);}
static const char *T(const char *s){return s;}
static const char *T1(const char *s,const char *a,const char *b){return s;}
static void aud_label(VidTrack*t,char *s,int n){snprintf(s,n,"AC3 5.1");}
static void set_audio(int i){select_calls++;selected=i;}
static void toast(const char*s,int i,void*p){}
'''
# Explicit primary and regression cases rather than a reimplementation of the decision.
suffix=r'''
int main(int argc,char**argv){assert(argc==2);mode=1;kind=1;alt=1;conversion_succeeds=1;learned=1; P.dts.dvTried=1;const char *name=argv[1];
if(!strcmp(name,"force")){playable=1;dts_tick();assert(convert_calls==1 && select_calls==0 && convert_idx==0);}
else if(!strcmp(name,"auto")){mode=0;dts_tick();assert(convert_calls==0 && select_calls==1 && selected==1);}
else if(!strcmp(name,"off")){mode=2;dts_tick();assert(convert_calls==0 && select_calls==0);}
else if(!strcmp(name,"failed")){conversion_succeeds=0;dts_tick();assert(convert_calls==1 && select_calls==1 && selected==1);}
else if(!strcmp(name,"compatible")){kind=0;dts_tick();assert(convert_calls==0 && select_calls==0);}
else if(!strcmp(name,"truehd")){kind=2;dts_tick();assert(convert_calls==0 && select_calls==1 && selected==1);}
else if(!strcmp(name,"only-dts")){alt=0;dts_tick();assert(convert_calls==1 && select_calls==0);}
else if(!strcmp(name,"unsupported")){unsupported=1;dts_tick();assert(convert_calls==1 && select_calls==0);}
else assert(0);
return 0;}
'''
with tempfile.TemporaryDirectory() as d:
    d=Path(d); (d/'harness.c').write_text(prefix+source[start:end]+suffix)
    subprocess.run(['cc','-std=c11','-O2',str(d/'harness.c'),'-o',str(d/'harness')],check=True)
    cases=['force','auto','off','failed','compatible','truehd','only-dts','unsupported']
    if len(sys.argv)>2 and sys.argv[2]=='baseline':
        r=subprocess.run([str(d/'harness'),'force'],stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert r.returncode!=0
        print('PASS baseline reproduces unwanted switch rather than starting conversion')
    else:
        for c in cases:subprocess.run([str(d/'harness'),c],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        print(f'PASS {len(cases)} actual C dts_tick policy scenarios')
