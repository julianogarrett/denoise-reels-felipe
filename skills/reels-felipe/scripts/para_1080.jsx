// Reels do Felipe: copia a sequência 4K (2160x3840) para uma nova em 1080x1920 e reduz tudo à metade.
// Uso: $.evalFile(lib); $.evalFile(este); return para1080('Reel_Toguro_v01','Reel_Toguro_v02_1080');
// Posições são normalizadas (não mudam); Scale do Motion x0,5 (o Transform é relativo à camada: não muda); Blurriness x0,5; crop em % não muda.
function _escala(p,f){if(!p)return 0;if(p.isTimeVarying()){var ks=p.getKeys();for(var i=0;i<ks.length;i++){var v=p.getValueAtKey(ks[i]);p.setValueAtKey(ks[i],v*f,true);}return ks.length;}p.setValue(p.getValue()*f,true);return 1;}
function para1080(orig,novo){
 var ss=app.project.sequences,o=null;for(var i=0;i<ss.numSequences;i++){if(ss[i].name==novo)return 'ja existe '+novo;if(ss[i].name==orig)o=ss[i];}
 if(!o)return 'sem '+orig;app.project.openSequence(o.sequenceID);o.clone();
 var c=null;for(var i=0;i<ss.numSequences;i++)if(ss[i].name==orig+' Copy')c=ss[i];if(!c)return 'clone falhou';c.name=novo;app.project.openSequence(c.sequenceID);
 var s=app.project.activeSequence;if(s.name!=novo)return 'ativa errada';
 var st=s.getSettings();st.videoFrameWidth=1080;st.videoFrameHeight=1920;s.setSettings(st);
 var n=0,nb=0;
 for(var t=0;t<s.videoTracks.numTracks;t++){var tr=s.videoTracks[t];for(var k=0;k<tr.clips.numItems;k++){var cl=tr.clips[k];
  for(var q=0;q<cl.components.numItems;q++){var cp=cl.components[q];var mn=cp.matchName;
   if(mn=='AE.ADBE Motion'){for(var j=0;j<cp.properties.numItems;j++){var pp=cp.properties[j];if(pp.displayName=='Scale'||pp.displayName=='Scale Height'||pp.displayName=='Scale Width'){_escala(pp,0.5);n++;}}}
   else if(mn=='AE.ADBE Gaussian Blur 2'){for(var j=0;j<cp.properties.numItems;j++){var pp=cp.properties[j];if(pp.displayName=='Blurriness'){_escala(pp,0.5);nb++;}}}
  }}}
 var s2=s.getSettings();
 return novo+' '+s2.videoFrameWidth+'x'+s2.videoFrameHeight+' | scales='+n+' blurs='+nb+' | V1='+s.videoTracks[0].clips.numItems+' V2='+s.videoTracks[1].clips.numItems+' V3='+s.videoTracks[2].clips.numItems+' V4='+(s.videoTracks.numTracks>3?s.videoTracks[3].clips.numItems:0);}
