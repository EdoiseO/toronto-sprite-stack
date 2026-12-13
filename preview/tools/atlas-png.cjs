// The private renderer emits non-interlaced 8-bit RGBA PNGs. Merge at the
// scanline level so Chromium cannot round premultiplied edge colours in
// unrelated sprites when an existing atlas is selectively refreshed.
const assert=require('node:assert/strict');
const {inflateSync,deflateSync,crc32}=require('node:zlib');

function decode({png,size,columns,keys}){
  assert.match(png,/^data:image\/png;base64,/);
  const bytes=Buffer.from(png.split(',')[1],'base64');
  const width=bytes.readUInt32BE(16),height=bytes.readUInt32BE(20);
  assert.equal(width,columns*size);
  assert.equal(height,Math.ceil(keys.length/columns)*size);
  assert.deepEqual([...bytes.subarray(24,29)],[8,6,0,0,0]);
  const blocks=[];
  for(let i=8;i<bytes.length;){
    const n=bytes.readUInt32BE(i);
    if(bytes.toString('ascii',i+4,i+8)==='IDAT')blocks.push(bytes.subarray(i+8,i+8+n));
    i+=12+n;
  }
  const raw=inflateSync(Buffer.concat(blocks)),stride=4*width+1;
  assert.equal(raw.length,stride*height);
  function paeth(a,b,c){
    const x=Math.abs(b-c),y=Math.abs(a-c),z=Math.abs(a+b-2*c);
    return x<=y&&x<=z?a:y<=z?b:c;
  }
  for(let row=0;row<raw.length;row+=stride){
    const filter=raw[row];
    assert.ok(filter<=4);
    for(let x=1;x<stride;x++){
      const i=row+x,a=x>4?raw[i-4]:0,b=raw[i-stride]||0,c=x>4&&row?raw[i-stride-4]:0;
      raw[i]+=[0,a,b,(a+b)>>1,paeth(a,b,c)][filter];
    }
  }
  return {raw,stride,bytes};
}

function pack(atlas,base,changed){
  const {raw,stride,bytes}=decode(atlas);
  if(base){
    const old=decode(base);
    const {size,keys,columns}=atlas;
    assert.equal(base.size,size);
    for(const [i,key] of keys.entries()){
      if(changed.includes(key))continue;
      const index=base.keys.indexOf(key);
      assert.ok(index>=0,'Missing prior artwork for '+key);
      const ox=index%base.columns*size,oy=Math.floor(index/base.columns)*size;
      const x=i%columns*size,y=Math.floor(i/columns)*size;
      for(let line=0;line<size;line++){
        const pos=(y+line)*stride+4*x+1;
        const src=(oy+line)*old.stride+4*ox+1;
        old.raw.copy(raw,pos,src,src+size*4);
      }
    }
  }
  // Reapply the Up filter and consolidate the IDAT chunks.
  for(let row=raw.length-stride;row>=0;row-=stride){
    raw[row]=2;
    if(row)for(let x=1;x<stride;x++)raw[row+x]-=raw[row-stride+x];
  }
  const stream=deflateSync(raw,{level:9}),block=Buffer.alloc(stream.length+12);
  block.writeUInt32BE(stream.length,0);
  block.write('IDAT',4);
  stream.copy(block,8);
  block.writeUInt32BE(crc32(block.subarray(4,-4)),block.length-4);
  const png=Buffer.concat([bytes.subarray(0,33),block,bytes.subarray(-12)]);
  return 'data:image/png;base64,'+png.toString('base64');
}

module.exports={decode,pack};
