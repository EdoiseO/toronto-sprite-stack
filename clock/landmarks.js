// Architectural details in the same east/south/up metre grid as orbit.gz.
// No billboard is anchored to the screen. Each visible face has its own winding.
const Landmarks=(()=>{
  const marquees=typeof module!=='undefined'?require('./marquees.js'):Marquees;
  const sites=[
    ['TD Canada Trust Tower · 161 Bay',[676,-438,269],[676,-438,235,-24,33,226]],
    ['BMO · First Canadian Place',[438,-688,311],[438,-688,269,46,31,251]],
    ['Blue Jays · Gardiner pylon',[-51,215,42],[-51,215,26,124,24,83]],
    ['Toronto sign · Nathan Phillips Square',[285.38,-1092.16,12],[288,-1083,2,16,56,96]],
    ['Canada Life weather beacon',[-37,-1020,103],[-37,-1020,81,42,30,153]]
  ];

  // The survey includes the spires in the extrusion heights. Give their
  // silhouettes room without raising the two landmarks above the skyline.
  // Change only the decoded mesh. Shared endpoints use the same integer map.
  function shape(buffer,count,facades=[]){
    const q=new Int16Array(buffer,0,count*14);
    // Re-label only ordinary walls belonging to each authored model. The
    // packed survey remains compatible with the overhead and rail tools.
    const materials={office:17,hotel:18,home:19,public:20,gold:21,ritz:22,terminal:23,malt:24};
    for(const [start,end,use] of facades){
      const role=materials[use];
      if(!role||start<0||end>count)continue;
      for(let i=start*14+11;i<end*14;i+=14)if(q[i]===1)q[i]=role;
    }
    for(let i=0;i<q.length;i+=14){
      const role=q[i+11],x=q[i]/8,y=q[i+1]/8;
      // Shift the three groups of procedural scenery off the reflecting
      // pool onto its apron. Move complete crowns, trunks and light posts.
      if((role===2||role===6)&&Math.abs(x-286)<55&&Math.abs(y+1090)<52){
        const u=.96126*(x-286)-.27564*(y+1090),v=.27564*(x-286)+.96126*(y+1090);
        if(role===2){
          if(u>-15&&u<2&&v>20&&v<37){q[i]+=302;q[i+1]-=78}
          if(u>8&&u<39&&v> -14&&v<15){q[i]+=43;q[i+1]-=129}
        }else if(u> -24&&u< -18&&v>19&&v<26){q[i]-=46;q[i+1]+=13}
      }
      if(role!==1)continue;
      const td=Math.abs(x-676)<=29&&Math.abs(y+438)<=29;
      const beacon=Math.abs(x+39)<=23&&Math.abs(y+1021)<=26;
      if(!td&&!beacon)continue;
      const cut=(td?186:58)*8;
      const z=q[i+2],u=q[i+5]+z,v=q[i+8]+z;
      if(Math.max(z,u,v)<=cut)continue;
      const ratio=td?48/72:14/40;
      const top=h=>h<=cut?h:cut+Math.round((h-cut)*ratio);
      const base=top(z);
      q[i+2]=base;q[i+5]=top(u)-base;q[i+8]=top(v)-base;
    }
  }

  const letters={
    C:[14,17,16,16,16,17,14],W:[17,17,17,21,21,27,17],
    A:[14,17,17,31,17,17,17],B:[30,17,17,30,17,17,30],
    D:[30,17,17,17,17,17,30],E:[31,16,16,30,16,16,31],
    G:[14,17,16,23,17,17,14],J:[7,2,2,2,2,18,12],L:[16,16,16,16,16,16,31],
    M:[17,27,21,21,17,17,17],N:[17,25,21,19,17,17,17],O:[14,17,17,17,17,17,14],
    R:[30,17,17,30,20,18,17],S:[15,16,16,14,1,1,30],T:[31,4,4,4,4,4,4],
    U:[17,17,17,17,17,17,14],Y:[17,17,10,4,4,4,4]
  };
  const rainbow=[0xff515e,0xff963d,0xffdf59,0x38e1a0,0x54cbff,0x727cff,0xe578ff];
  const white=0xfff9ea,steel=0x657589,edge=0x2a3547;
  // Form interleaved triangles with colour, material and local coordinates.
  // The few soft lamp halos are last so their depth writes can stay off.
  function geometry(study=false){
    const faces=[],glows=[];
    function frame(x,y,a=16){
      const c=Math.cos(a*Math.PI/180),s=Math.sin(a*Math.PI/180);
      const local=(u,v,z)=>[x+c*u+s*v,y-s*u+c*v,z];
      function quad(a,b,c,d,rgb,kind=0,shade=1,stream=faces,u0=0,u1=1){
        const red=(rgb>>16)*shade/255,green=((rgb>>8)&255)*shade/255,blue=(rgb&255)*shade/255;
        const add=(p,u,v)=>stream.push(...p,red,green,blue,kind,u,v);
        add(a,u0,0);add(b,u1,0);add(c,u1,1);add(a,u0,0);add(c,u1,1);add(d,u0,1);
      }
      function rect(u,v,z,w,h,rgb,kind=0,shade=1){
        quad(local(u-w/2,v,z),local(u+w/2,v,z),local(u+w/2,v,z+h),local(u-w/2,v,z+h),rgb,kind,shade);
      }
      function floor(u,v,z,w,d,rgb,kind=0){
        quad(local(u-w/2,v-d/2,z),local(u+w/2,v-d/2,z),local(u+w/2,v+d/2,z),local(u-w/2,v+d/2,z),rgb,kind);
      }
      function box(u,v,z,w,d,h,rgb,kind=0){
        const p=u-w/2,q=u+w/2,f=v+d/2,b=v-d/2;
        floor(u,v,z+h,w,d,rgb,kind);
        rect(u,f,z,w,h,rgb,kind,.93);rect(u,b,z,w,h,rgb,kind,.77);
        for(const side of [p,q])quad(local(side,b,z),local(side,f,z),local(side,f,z+h),local(side,b,z+h),
          rgb,kind,side===p?.69:.84);
      }
      function text(word,u,v,z,k,ink,kind=1,depth=0,dy=k){
        const start=u-(word.length*6-1)*k/2;
        [...word].forEach((letter,i)=>{
          const rgb=Array.isArray(ink)?ink[i]:ink;
          letters[letter].forEach((bits,row)=>{
            let t=0;
            while(t<5){
              if(!(bits&(16>>t))){t++;continue}
              const j=t;while(t<5&&(bits&(16>>t)))t++;
              const mid=start+(6*i+(j+t)/2)*k,bottom=z+(6-row)*dy;
              if(depth)box(mid,v,bottom,(t-j)*k,depth,dy,rgb,kind);
              else rect(mid,v,bottom,(t-j)*k,dy,rgb,kind);
            }
          });
        });
      }
      function glow(u,v,z,size,rgb,kind=20){
        const p=local(u,v,z);
        quad(p,p,p,p,rgb,kind,size,glows);
      }
      function panel(u,v,z,w,h,kind,u0=0,u1=1){
        quad(local(u-w/2,v,z),local(u+w/2,v,z),local(u+w/2,v,z+h),local(u-w/2,v,z+h),
          white,kind,1,faces,u0,u1);
      }
      return {rect,box,text,floor,glow,panel,point:local};
    }

    // Green, four-sided shield above Brookfield Place, with a stepped cap.
    const td=frame(676,-438);
    for(let i=0;i<5;i++){
      const side=36-i*5;
      td.box(0,0,233.8+2*i,side,side,2.1,0x83939d);
      td.box(0,0,235.55+2*i,side+.2,side+.2,.27,0xaec9d9,7);
    }
    td.box(0,0,243,14,14,14.2,edge);
    td.box(0,0,257,2.2,2.2,2.4,0xcdd9d6,7);
    td.box(0,0,259,.72,.72,3.6,white,7);
    td.box(0,0,262.5,1,1,.7,0xff4435,1);
    td.glow(0,0,263,4,0xff3523);
    // The detailed district signs depend on their own walls and rooflines.
    if(study){
      for(let i=0;i<4;i++){
        const s=frame(676,-438,16+90*i);
        s.panel(0,7.17,243.7,13.7,13.1,32+marquees.tile.td);
        s.glow(0,7.3,250,21,0x1ada64);
      }

      // Four BMO signs sit on the four faces of the same limestone parapet.
      for(let i=0;i<4;i++){
        const s=frame(438,-688,16+90*i),v=i%2?31.4:30.6;
        s.box(0,v-2.2,281.9,33,4.4,10.2,0xc1cbd1,8);
        s.rect(0,v+.02,282.45,32,9.1,0xdde8f6,7);
        s.panel(0,v+.11,282.45,32,9.1,32+marquees.tile.bank);
        s.glow(0,v+.26,287,23,0x68adff);
      }
      marquees.geometry(frame);
    }else{
      const shield=['1111111111100','1111111111110','0001100110011','0001100110011',
        '0001100110011','0001100110011','0001100110011','0001100000011','0001100111110','0001100111100'];
      function tdPixels(s,u,v,z,pitchX,pitchY){
        shield.forEach((row,j)=>[...row].forEach((p,k)=>{
          if(p==='1')s.rect(u+(k-6)*pitchX,v,z-j*pitchY,pitchX,pitchY,white,1);
        }));
      }
      for(let i=0;i<4;i++){
        const s=frame(676,-438,16+90*i);
        s.rect(0,7.04,243.7,13.7,13.1,0x009b48,1);
        tdPixels(s,0,7.08,253.91,.86,.9);
        s.glow(0,7.3,250,21,0x1ada64);
      }
      // 160 Front. The broad faces carry their signs under the high
      // west end of the curved roof. The east sign sits one step above
      // the upper inlet. The backing reaches the stepped glass behind it.
      // A 2 m stair projects up to cos(16°) + sin(16°) metres on either
      // side of its street wall. Seat both sets of signs past the treads.
      const mount=1.35;
      for(const [angle,u,wall,z] of [[16,-20,22,211],[196,20,22,211],
          [106,0,28,198.5],[286,0,30,211]]){
        const s=frame(202,-289,angle),v=wall+mount;
        s.box(u,wall,z-.25,11.5,2*mount,11.5,0x254154);
        s.rect(u,v+.11,z,11,11,0x159f47,1);
        tdPixels(s,u,v+.19,z+8.38,.6875,.72);
        s.glow(u,v+.35,z+5.5,12,0x32c577);
      }

      // Four BMO signs sit on the four faces of the same limestone parapet.
      for(let i=0;i<4;i++){
        const s=frame(438,-688,16+90*i),v=i%2?31.4:30.6;
        s.box(0,v-2.2,281.9,33,4.4,10.2,0xc1cbd1,8);
        s.rect(0,v+.02,282.45,32,9.1,0xdde8f6,7);
        s.text('BMO',-4.85,v+.08,283.38,1.02,0x004695);
        for(let j=-6;j<=6;j++){
          const width=1.22*Math.round(Math.sqrt(43-j*j));
          s.rect(10.1,v+.09,286.74+j*.61,width,.61,0xed1738,1);
        }
        for(let j=-4;j<=4;j++)s.rect(10.1+j*.635,v+.16,286.5+(.67*(2-Math.abs(Math.abs(j)-2))),.64,.85,white,1);
        s.glow(0,v+.26,287,23,0x68adff);
      }
      // 155 Wellington. The two pairs of shields wrap opposite corners
      // of the plant room. The smaller one faces east over the entrance.
      // Short runs of gold suggest the lion's profile, globe and waves.
      const lion=[
        '...####.##.........',
        '..##.####..........',
        '..#.###.##.........',
        '.####..####...###..',
        '.##.#####.#..#.#.#.',
        '..###..###..#..#..#',
        '......##.#..#######',
        '.#####..###.#..#..#',
        '...####..##..#.#.#.',
        '.##....#####..###..',
        '...####...####.....',
        '.##....###...#####.',
        '...####...####.....',
        '.......###....####.'
      ];
      function bankShield(angle,u,wall,z,w,h){
        const s=frame(102,-335,angle),v=wall+mount+.05,px=w/21,py=h/26;
        s.box(u,wall,z,w,2*mount,h,0x14273b);
        s.rect(u,v,z+py,w,h-py,0x114ca4,1);
        s.rect(u,v,z,w*.68,py,0x114ca4,1);
        s.rect(u,v+.05,z+h-py*.5,w,py*.5,0x93b7d0,1);
        lion.forEach((row,j)=>{
          for(const m of row.matchAll(/#+/g))
            s.rect(u+(m.index+m[0].length/2-9.5)*px,v+.07,z+(24-j)*py,
                   m[0].length*px,py,0xffc448,1);
        });
        s.text('RBC',u,v+.07,z+2.5*py,px,white,1,0,py);
        s.glow(u,v+.12,z+h/2,w*1.48,0x4075ed);
      }
      bankShield(16,-18,28,170,6.4,8);
      bankShield(196,-8,28,170,6.4,8);
      bankShield(106,21,24,173,6,7.5);
      bankShield(286,21,24,170,6,7.5);
      // The low shield fits the short bay clear of the folded glass.
      bankShield(106,32.75,13,30,3.6,4.7);

      // Rees and Bremner. The two long faces read from opposite directions
      // along the Gardiner. The end strips and column complete the wrap.
      const post=frame(-51,215,106);
      post.box(0,0,.03,8,5.6,.8,steel);
      post.box(0,0,.8,3.6,3.6,27.5,0x465783);
      for(const x of [-1.86,1.86]){
        post.box(x,0,1.2,.19,3.7,26,0x4ba8ff,1);
      }
      post.box(0,0,27.9,16.9,4.1,.6,edge);
      post.box(0,0,28.3,17.1,4.3,9.5,0x1847b2,7);
      for(const side of [106,286]){
        const s=frame(-51,215,side);
        s.rect(0,2.19,28.45,16.9,9.14,0x0049af,4);
        s.text('BLUE',0,2.23,33.32,.546,white);
        s.text('JAYS',0,2.23,29.05,.546,white);
        for(const x of [-7.32,7.32])s.rect(x,2.25,29,.47,8.05,0xff453d,1);
        s.glow(0,2.46,33,14,0x2391ff);
      }
      for(const side of [16,196]){
        const s=frame(-51,215,side);
        s.rect(0,8.59,28.42,4.1,9.2,0x1369d4,4);
        for(let i=0;i<3;i++)s.rect(0,8.63,29+i*2.7,3.9,.38,0xdcf6ff,1);
      }

      // The entry is part of the tower at ground level. Group the glazing
      // into broad bays and draw the marquee with the city's 5 × 7 letters.
      const door=frame(0,0);
      door.box(-2,13,.04,32,16,9,0x61758c);
      for(let x=-16;x<14;x+=4){
        door.rect(x,21.2,1.15,3.25,6.8,x%8?0xb18460:0xe5bd83,1);
        door.rect(x,21.35,4.5,3.3,.42,0x526478);
        if(x%8)door.glow(x,22,3,6,0xffb46c);
      }
      for(let j=-4;j<=4;j++){
        const front=27-Math.floor(j*j/6);
        door.box(4*j-2,front-3,8.1,4,8,1.2,0xb0bcca,8);
        door.rect(4*j-2,front+1.12,8.2,4,.46,0xeed2a0,1);
      }
      door.box(-2,20.8,9.3,28,1.6,4,0x2c3d53,8);
      door.text('CN',-10.7,21.8,9.86,.42,white);
      door.text('TOWER',1.8,21.8,9.86,.42,white);
      for(let j=0;j<4;j++)door.box(-2,26+2*j,.03,24,2,.28*(4-j),0x899bac,8);
      for(const x of [-15,11])for(const y of [36,45,54,63]){
        door.box(x,y,0,.64,.64,1.5,edge);
        door.box(x,y,1.5,.78,.78,.5,0xffd5a0,1);
        door.glow(x,y,1.55,5,0xffb062);
      }
    }

    // Nathan Phillips Square. The sign faces Queen Street across the pool.
    // Keep the survey's west-side pavilion clear of the water and arches.
    const square=frame(286,-1090);
    square.floor(1,17,.09,59,48,0x939799,9);
    square.box(1,18,.11,54,36.5,.27,0xb2bcc6,8);
    square.floor(1,18,.39,52,35,0x376488,5);
    const sign=frame(285.38,-1092.16);
    sign.box(0,0,.14,30,1.5,.53,0x9a9caa);
    sign.text('TORONTO',0,0,.67,.539,rainbow,1,.92,3/7);
    for(let i=-3;i<=3;i++){
      const hue=rainbow[i+3];
      sign.glow(i*3.234,.6,2.25,5,hue);
      square.floor(i*3.234,4,.41,2.95,6.4,hue,6);
    }
    // White north, yellow east, red south, black west. Thin dividers
    // preserve the four directions of the Medicine Wheel at close range.
    for(let y=-7;y<=7;y++)for(let x=-7;x<=7;x++){
      const d=x*x+y*y;
      if(d>56)continue;
      const rgb=d>47||Math.abs(x)===Math.abs(y)?0xd6dadd:
        Math.abs(x)>Math.abs(y)?x>0?0xffd62a:0x10111c:y>0?white:0xfc253b;
      sign.box(-12.97+.22*x,0,2.18+.22*y,.22,.8,.22,rgb,1);
    }
    ['000000010000000','000000111000000','000010111010000','000011111110000',
     '001001111100100','001111111111100','111111111111111','011111111111110',
     '001111111111100','000111111111000','001111111111100','000000010000000',
     '000000010000000','000000010000000'].forEach((row,y)=>[...row].forEach((cell,x)=>{
      if(cell==='1')sign.box(13.02+.22*(x-7),0,3.53-y*.22,.22,.75,.22,0xff3f50,1);
    }));
    // Three Freedom Arches span the short axis. Thin lights follow the soffit.
    for(const x of [-18,1,20]){
      for(let i=0;i<=40;i++){
        const v=18+(i-20)*.9,h=1.05+9.9*(1-((i-20)/20)**2);
        const overlap=.54+Math.abs(i-20)*.05;
        square.box(x,v,h-overlap,1.04,.9,overlap+.24,0xb9c6cf,8);
        square.box(x,v,h-overlap-.10,.72,.89,.12,0xffe3bc,7);
        square.floor(x-.32,v,h+.25,.16,.9,0xffdfaa,7);
      }
      for(const y of [0,36])square.box(x,y,.12,1.55,1.63,1.65,0xc7c0b1,8);
    }

    // Canada Life. The metal frame, lamps and globe turn with the rest of
    // the roof. The diffuse halo is the only element that faces the lens.
    const wx=frame(-37,-1020);
    wx.box(0,0,71.4,12,11,3,0xb39d81,8);
    wx.box(0,0,74.4,9,8,2.3,0xcab496,8);
    wx.box(0,0,76.7,6.7,6.7,1.3,steel);
    for(const u of [-1,1])for(const v of [-1,1])wx.box(1.78*u,1.78*v,78,.37,.37,15,steel,8);
    for(let i=0;i<9;i++){
      wx.box(0,0,78.5+1.62*i,3.63,3.63,.77,0xffead0,3);
      wx.box(0,0,79.29+1.62*i,4,4,.25,0x494f55);
    }
    wx.box(0,0,92.1,3.1,3.1,1.3,0xc4b594);
    for(let j=-5;j<=5;j++){
      const d=.86*Math.sqrt(31-j*j);
      wx.box(0,0,95.43+j*.43,d,d,.43,white,2);
    }
    wx.glow(0,0,95.65,12,white,21);
    return {vertices:new Float32Array(faces.concat(glows)),solid:faces.length/9,halo:glows.length/9};
  }

  // Tiny current-weather illustration, independent of CN Tower colours.
  // The actual beacon uses a forecast. Do not invent a temperature trend
  // when the user selects a preset or a report is missing.
  function weatherCode(p){
    if(p.snow>0)return 3;
    if(p.rain>0||p.hail>0)return 2;
    return p.cloud>=.5||p.mist>.6?1:0;
  }
  function thermometer(){
    let first,last,trend=0;
    return report=>{
      if(!report||!Number.isFinite(report.temperature)||!Number.isFinite(report.time)){
        first=last=undefined;trend=0;
      }else if(!last||report.time<last.time||report.time-last.time>3600000){
        first=last=report;trend=0;
      }else if(report.time>last.time){
        if(report.time-first.time>3600000)first=last;
        const delta=report.temperature-first.temperature;
        trend=Math.abs(delta)<.5?0:Math.sign(delta);
        last=report;
      }
      return trend;
    };
  }

  function bind(gl,program,study=false){
    const {vertices,solid,halo}=geometry(study),trend=thermometer();
    const vao=gl.createVertexArray();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);
    for(let i=0;i<3;i++){
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i,3,gl.FLOAT,false,36,12*i);
    }
    gl.bindVertexArray(null);
    return (use,pass,m,moving)=>{
      const u=use(program);
      gl.uniform1i(u.landmarkPass,pass);
      gl.uniform4f(u.beacon,weatherCode(m.weather),trend(m.weather.report),moving?1:0,
        Number(m.date.slice(5,7))>=11||Number(m.date.slice(5,7))<=3?1:0);
      gl.bindVertexArray(vao);
      gl.drawArrays(gl.TRIANGLES,0,solid);
      if(m.alt<8&&pass!==2){
        gl.enable(gl.BLEND);gl.depthMask(false);
        gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE,gl.ZERO,gl.ONE);
        gl.drawArrays(gl.TRIANGLES,solid,halo);
        gl.depthMask(true);gl.disable(gl.BLEND);
      }
      gl.bindVertexArray(null);
    };
  }
  function signs(study=false){
    return study?marquees.sites:[marquees.aquarium,marquees.entrance,marquees.terrace,
      ['RBC Centre · 155 Wellington West',[102,-335,196],[102,-335,123,161,31,320]]];
  }
  return {sites,signs,geometry,shape,weatherCode,thermometer,bind};
})();
if(typeof module!=='undefined')module.exports=Landmarks;
