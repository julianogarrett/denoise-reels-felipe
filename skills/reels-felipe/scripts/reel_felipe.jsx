// Reels do Felipe (dez/2026). Uso: var NOME='Emma',BRUTO='emma_chamberlain.mp4',GANCHO='emma'; $.evalFile(lib); $.evalFile(este); return <funcao>(...)
// Tamanho (22/12/2026): monta direto em 1080x1920 (regra); sequencia 2160x3840 antiga continua funcionando, as escalas saem da largura da sequencia.
//  - Felipe na tela dividida: bruto 2160x3840 = 50 em 1080, 100 em 4K. Bruto de outro tamanho: defina antes var ESC_FELIPE=<escala>.
//  - enquadra(sc,px,py): sc e o valor final do Motion naquela sequencia (bruto 4K em 1080: 50 = tela cheia exata).
//  - split(plano): plano novo, calculado em 1080x1920, tem ct/cb (crop de cima e de baixo, %) e py:
//      {s,e,sc,px,py,ct,cb,bg}  preenche: sc=max(1080/w,960/h)*100 | inteira: sc=min(0.92*1080/w,0.90*960/h)*100 e bg=cor da borda (fundo_<bg>.png de 1080x960)
//    plano antigo, calculado em 2160x3840, tem crop (igual em cima e embaixo): {s,e,sc,px,crop,bg}, fundo de 2160x1920.
//  - gancho: os PNGs do gancho_png.sh sao 2160x3840 e entram em 50 na sequencia 1080.
var SEQ_NAME='Reel_'+NOME+'_v01';
function readJSON(p){var f=new File(p);f.encoding='UTF-8';f.open('r');var t=f.read();f.close();return eval('('+t+')');}
function itemByPath(par,path){for(var i=0;i<par.children.numItems;i++){var c=par.children[i];if(c.type==2){var r=itemByPath(c,path);if(r)return r;}else{try{if(c.getMediaPath()==path)return c;}catch(e){}}}return null;}
function largura(s){return Number(s.getSettings().videoFrameWidth);}
function escFelipe(s){return (typeof ESC_FELIPE!='undefined'&&ESC_FELIPE)?ESC_FELIPE:100*largura(s)/2160;}
function ativa(){var s=app.project.activeSequence;if(!s||s.name!=SEQ_NAME)return null;SEQID=s.sequenceID;return s;}
function backup(etapa){var w=getSeqByName(SEQ_NAME);var nm='Reel_'+NOME+'_BACKUP_antes_'+etapa;if(getSeqByName(nm))return 'ja existe';app.project.openSequence(w.sequenceID);app.project.activeSequence.clone();
 var ss=app.project.sequences;for(var i=0;i<ss.numSequences;i++){if(ss[i].name==SEQ_NAME+' Copy'){ss[i].name=nm;}}app.project.openSequence(w.sequenceID);return 'backup '+(getSeqByName(nm)?'ok':'NAO ACHEI')+', ativa='+app.project.activeSequence.name;}
function binFor(path){var root=ensureBin(app.project.rootItem,'30 IMAGENS');var n=NOME+' - Imagens';if(path.indexOf('Videos Reels')>=0)n=NOME+' - Videos';else if(path.indexOf('Prints YouTube')>=0)n=NOME+' - Prints';return ensureBin(root,n);}
function broll(jp,de,ate){var P=readJSON(jp);var s=ativa();if(!s)return 'ativa errada';var tr=s.videoTracks[2];var log=[];
 for(var k=de;k<Math.min(ate,P.length);k++){var p=P[k];var it=itemByPath(app.project.rootItem,p.f);
  if(!it){var b=binFor(p.f);app.project.importFiles([p.f],true,b,false);it=itemByPath(b,p.f);}
  if(!it){log.push(k+' NAO IMPORTOU');continue;}
  try{it.setColorLabel(LABEL.foto);}catch(e){}
  var c=place(tr,it,p.s,p.e,p.i);if(!c){log.push(k+' falhou');continue;}
  log.push(k+' '+c.start.seconds.toFixed(2)+'-'+c.end.seconds.toFixed(2));}
 return log.join(' | ')+' || V3='+tr.clips.numItems;}
function semAudioV3(){var s=ativa();if(!s)return 'x';var n=0;for(var t=0;t<s.audioTracks.numTracks;t++){var tr=s.audioTracks[t];for(var i=tr.clips.numItems-1;i>=0;i--){var c=tr.clips[i];var nm=c.projectItem?c.projectItem.name:'';if(nm!=BRUTO&&nm.indexOf('.wav')<0){c.remove(false,false);n++;}}}return 'audios de broll removidos='+n;}
function split(jp,fdir){var T=readJSON(jp);var s=ativa();if(!s)return 'ativa errada';
 var v1=s.videoTracks[0],v2=s.videoTracks[1],v3=s.videoTracks[2];var log=[];var nb=0,nc=0;var W=largura(s),ef=escFelipe(s);
 var fb=ensureBin(ensureBin(app.project.rootItem,'30 IMAGENS'),NOME+' - Fundos');
 for(var k=0;k<T.length;k++){var o=T[k];var c=clipAt(v3,snap(o.s));if(!c){log.push('sem V3 '+o.s);continue;}
  var novo=(o.ct!==undefined||o.cb!==undefined);var f=W/(novo?1080:2160);var kt=novo?(o.ct||0):(o.crop||0),kb=novo?(o.cb||0):(o.crop||0);
  var mo=comp(c,'Motion');prop(mo,'Scale').setValue(o.sc*f,true);prop(mo,'Position').setValue([o.px||0.5,o.py===undefined?0.25:o.py],true);
  var cb=prop(mo,'Crop Bottom');var ct=prop(mo,'Crop Top');if(cb){cb.setValue(kb,true);if(ct)ct.setValue(kt,true);if(kt>0||kb>0)nc++;}else if(kt>0||kb>0)log.push('sem crop '+o.s);
  if(o.bg){var fp=fdir+'/fundo_'+o.bg+'.png';var it=itemByPath(fb,fp);if(!it){app.project.importFiles([fp],true,fb,false);it=itemByPath(fb,fp);}
   if(it){try{it.setColorLabel(LABEL.cor);}catch(e){}var b=place(v2,it,o.s,o.e,0);if(b){var bm=comp(b,'Motion');prop(bm,'Scale').setValue(100*f,true);prop(bm,'Position').setValue([0.5,0.25],true);nb++;}else log.push('fundo falhou '+o.s);}}
 }
 var fr=Number(s.timebase)/TPS;var nd=0,parc=[];
 for(var i=0;i<v1.clips.numItems;i++){var a=v1.clips[i];var as=a.start.seconds,ae=a.end.seconds;var cov=0;
  for(var j=0;j<v3.clips.numItems;j++){var b3=v3.clips[j];var o0=Math.max(as,b3.start.seconds),o1=Math.min(ae,b3.end.seconds);if(o1>o0)cov+=o1-o0;}
  if(cov>fr){var m=comp(a,'Motion');prop(m,'Position').setValue([0.5,0.8333],true);prop(m,'Scale').setValue(ef,true);nd++;if(ae-as-cov>fr)parc.push(as.toFixed(2)+'-'+ae.toFixed(2));}}
 return W+'px V3='+T.length+' crops='+nc+' fundos='+nb+' V1 descidos='+nd+' parciais=['+parc.join(',')+'] '+log.join(' | ');}
function enquadra(sc,px,py){var s=ativa();if(!s)return 'x';var v1=s.videoTracks[0],v3=s.videoTracks[2];var fr=Number(s.timebase)/TPS;var n=0;
 for(var i=0;i<v1.clips.numItems;i++){var a=v1.clips[i];var cov=0;for(var j=0;j<v3.clips.numItems;j++){var b3=v3.clips[j];var o0=Math.max(a.start.seconds,b3.start.seconds),o1=Math.min(a.end.seconds,b3.end.seconds);if(o1>o0)cov+=o1-o0;}
  if(cov<=fr){var m=comp(a,'Motion');prop(m,'Scale').setValue(sc,true);prop(m,'Position').setValue([px,py],true);n++;}}
 return 'tela cheia enquadrados='+n;}
function anim(ePath,starts){var s=ativa();if(!s)return 'ativa errada';var E=readJSON(ePath);var tr=s.videoTracks[2];var log=[];
 for(var i=0;i<starts.length;i++){var st=snap(starts[i]);var c=clipAt(tr,st);if(!c){log.push('sem '+starts[i]);continue;}
  if(!comp(c,'AE.ADBE Geometry'))addBlurTransform(2,st);c=clipAt(tr,st);var ok=applySmoothUp(c,E);log.push(starts[i]+(ok?' ok':' FALHOU'));}
 return log.join(' | ');}
function gancho(leva,T){var s=ativa();if(!s)return 'ativa errada';app.enableQE();
 if(s.videoTracks.numTracks<4){qe.project.getActiveSequence().addTracks(1,s.videoTracks.numTracks,0,1,0,0,0);}
 var tr=s.videoTracks[3];if(tr.clips.numItems>0)return 'V4 ja tem clipes';
 var b=ensureBin(ensureBin(app.project.rootItem,'30 IMAGENS'),NOME+' - Textos');var log=[];
 for(var k=0;k<T.length;k++){var fp=leva+'/02. Brolls/Textos gancho/gancho_'+GANCHO+'_0'+(k+1)+'.png';var it=itemByPath(b,fp);if(!it){app.project.importFiles([fp],true,b,false);it=itemByPath(b,fp);}
  if(!it){log.push(k+' nao importou');continue;}try{it.setColorLabel(LABEL.cartela);}catch(e){}
  var c=place(tr,it,T[k][0],T[k][1],0);if(c)prop(comp(c,'Motion'),'Scale').setValue(100*largura(s)/2160,true);log.push(c?(k+' ok '+c.start.seconds.toFixed(3)+'-'+c.end.seconds.toFixed(3)):(k+' falhou'));}
 return log.join(' | ');}
function legenda(fp){var s=ativa();if(!s)return 'ativa errada';var b=ensureBin(app.project.rootItem,'40 LEGENDAS');var it=itemByPath(b,fp);if(!it){app.project.importFiles([fp],true,b,false);it=itemByPath(b,fp);}
 if(!it)return 'nao importou';var r=s.createCaptionTrack(it,0,Sequence.CAPTION_FORMAT_SUBTITLE);return 'criada '+r;}
function musica(dir,P){var s=ativa();if(!s)return 'ativa errada';
 if(s.audioTracks.numTracks<4){app.enableQE();qe.project.getActiveSequence().addTracks(0,0,1,1,3,0,0);}
 var bin=ensureBin(ensureBin(app.project.rootItem,'10 ÁUDIO'),NOME+' - Música e SFX');var log=[];
 for(var k=0;k<P.length;k++){var p=P[k];var fp=dir+'/'+p[0];var it=itemByPath(bin,fp);if(!it){app.project.importFiles([fp],true,bin,false);it=itemByPath(bin,fp);}
  if(!it){log.push('nao importou '+p[0]);continue;}try{it.setColorLabel(p[5]=='m'?LABEL.musica:LABEL.sfx);}catch(e){}
  var tr=s.audioTracks[p[1]];var c=place(tr,it,p[2],p[3],p[4]);if(!c){log.push('falhou '+p[0]);continue;}
  lvl(c,p[6]);log.push('A'+(p[1]+1)+' '+c.start.seconds.toFixed(2)+'-'+c.end.seconds.toFixed(2)+' '+p[0].substr(0,22));}
 return log.join(' | ')+' || A='+s.audioTracks.numTracks;}
