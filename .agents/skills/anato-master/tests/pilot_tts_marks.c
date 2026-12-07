/* Technical fixture only: timestamps emitted by eSpeak, not human reviewed. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <espeak-ng/speak_lib.h>
static FILE *pcm;
static int callback(short *wav,int n,espeak_EVENT *events) {
    if(wav && n>0 && fwrite(wav,sizeof(short),n,pcm)!=(size_t)n) return 1;
    for(espeak_EVENT *e=events;e && e->type!=espeakEVENT_LIST_TERMINATED;e++)
        if(e->type==espeakEVENT_WORD) printf("%d %d %d\n",e->audio_position,e->text_position,e->length);
    return 0;
}
int main(int argc,char **argv) {
    if(argc!=3) return 2;
    pcm=fopen(argv[1],"wb"); if(!pcm) return 3;
    int rate=espeak_Initialize(AUDIO_OUTPUT_SYNCHRONOUS,0,NULL,0);
    if(rate<=0 || espeak_SetVoiceByName("es")!=EE_OK) return 4;
    fprintf(stderr,"RATE=%d\n",rate);
    espeak_SetParameter(espeakRATE,145,0);
    espeak_SetSynthCallback(callback);
    if(espeak_Synth(argv[2],strlen(argv[2])+1,0,POS_CHARACTER,0,espeakCHARS_UTF8|espeakENDPAUSE,NULL,NULL)!=EE_OK) return 5;
    espeak_Synchronize(); espeak_Terminate(); fclose(pcm); return 0;
}
