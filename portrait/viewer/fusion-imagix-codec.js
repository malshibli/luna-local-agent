// Independent browser encoder based on Imagix_Crystal_Ball_RE/tools/orb_encode.py.
// 2016 columns, 90 RGB LEDs, tip first, 2 zero header bits, MSB first.
// No firmware modification or physical streaming performed by this module.
export function imagixCodec(size=256,cpr=2016){
 const LED=90,B=34,bayer=[0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5],center=(size-1)/2;
 const samples=new Int32Array(cpr*LED),threshold=new Float32Array(samples.length);
 for(let c=0;c<cpr;c++){const a=-2*Math.PI*c/cpr;for(let s=0;s<LED;s++){const r=(89-s)/89*center;let x=Math.round(center+r*Math.cos(a)),y=Math.round(center+r*Math.sin(a));samples[c*LED+s]=4*(y*size+x);threshold[c*LED+s]=(bayer[(c%4)*4+s%4]+.5)/16*255;}}
 const lookup=new Int32Array(size*size).fill(-1);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){let dx=x-center,dy=y-center,r=Math.hypot(dx,dy)/center;if(r>1)continue;let c=Math.round(((-Math.atan2(dy,dx)+2*Math.PI)%(2*Math.PI))*cpr/(2*Math.PI))%cpr,s=Math.max(0,Math.min(89,Math.round(89*(1-r))));lookup[y*size+x]=c*LED+s;}
 function encode(rgba){if(rgba.length!==size*size*4)throw Error('Source geometry');const packet=new Uint8Array(cpr*B);for(let c=0;c<cpr;c++){for(let s=0;s<LED;s++){const i=c*LED+s,p=samples[i],t=threshold[i];for(let ch=0;ch<3;ch++){const bit=2+s*3+ch;if(rgba[p+ch]>t)packet[c*B+(bit>>3)]|=128>>(bit&7);}}}return packet;}
 function decode(packet,output){if(packet.length!==cpr*B)throw Error('Orb frame length');for(let c=0;c<cpr;c++)if(packet[c*B]&192)throw Error('Orb header bits');for(let i=0;i<lookup.length;i++){const j=lookup[i],o=i*4;output[o+3]=255;if(j<0){output[o]=output[o+1]=output[o+2]=0;continue;}const c=Math.floor(j/LED),s=j%LED;for(let ch=0;ch<3;ch++){const bit=2+s*3+ch;output[o+ch]=packet[c*B+(bit>>3)]&(128>>(bit&7))?255:0;}}return output;}
 return {encode,decode,size,cpr,bytes:cpr*B};
}
export function codecSelfTest(){const c=imagixCodec(8),white=new Uint8Array(8*8*4).fill(255),black=new Uint8Array(8*8*4),a=c.encode(white),b=c.encode(black),out=c.decode(a,new Uint8Array(8*8*4));if(a.length!==68544||b.some(v=>v!==0)||a[0]!==63||a[33]!==255||out[(4*8+4)*4]!==255)throw Error('Codec test failed');return true;}
