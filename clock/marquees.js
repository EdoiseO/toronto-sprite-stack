// The letters and moving displays are world surfaces. The same geometry is
// visible from both directions in the shadow, reflection and regular passes.
const Marquees=(()=>{
  // Indices stay in sync with the sign materials in landmarks.glsl.
  const tile={rogers:0,ripley:1,jays:2,baseball:3,arena:4,square:5,bank:6,td:7,
    life:8,well:9,arts:10,records:11,festival:12,city:13,pwc:14,park:15,
    tower:16,royal:17,bremner:18,telus:19,rbc:20,loop:21,corner:22,night:23,tiff:24,wales:25,alex:26,quay:27,redpath:28,union:29,cyan:30,ribbon:31,
    ocean:32,arch:33,mtcc:34,marriott:35,sam:36,blade:37,red:38,white:39};
  const aquarium=['Ripley’s · Rooftop sharks',[76,8,34],[76,8,11,15,65,166]];
  const entrance=['CN Tower · Entrance',[6,21,23],[6,21,9,17,30,115]];
  const terrace=['TD Terrace · 160 Front West',[202,-289,252],[202,-289,202,49,28,245]];
  const sites=[
    ['Rogers Centre · South sign',[-133,220,62],[-133,220,39,18,26,164]],
    aquarium,
    ['Ripley’s · Bremner entrance',[91,44,29],[91,44,12,20,33,100]],
    entrance,
    ['Rod Robbie Bridge',[-89,-42,30],[-89,-42,10,201,63,142]],
    terrace,
    ['Scotiabank Arena · South sign',[673,-46,59],[673,-46,38,27,39,157]],
    ['Maple Leaf Square · Video board',[595,-69,53],[595,-69,31,-79,32,87]],
    ['The Well · Front and Spadina',[-575,-25,28],[-575,-25,11,27,33,119]],
    ['Yonge–Dundas · Sankofa Square',[506,-1525,63],[506,-1525,24,13,39,212]],
    ['TIFF Lightbox · King Street',[-239,-446,24],[-239,-446,11,14,49,121]],
    ['South Core · TELUS Harbour',[514,-80,149],[514,-80,115,55,28,168]],
    ['South Core · PwC',[416,-50,133],[416,-50,98,50,34,164]],
    ['Redpath Sugar · West wall',[1290,-22,56],[1290,-22,31,-44,28,160]],
    ['Harbourfront Centre · 235 Queens Quay',[364,399,21],[364,399,10,108,42,119]]
  ];
  // One 4 × 10 sheet. Transparent gutters protect the edges of mipmapped
  // channel letters. Each slot can be repainted without touching the rest.
  const W=512,H=192,cols=4,rows=10,margin=8;
  function graphics(ctx,sheet,logos){
    const pale='#fff9ee',ice='#89dcff',red='#fa333b',blue='#074aac',navy='#031338';
    const box=(x,y,w,h,c)=>{ctx.fillStyle=c;ctx.fillRect(x,y,w,h)};
    function text(str,x,y,w,h,c,font='bold 100px Arial, sans-serif'){
      ctx.save();ctx.font=font;ctx.textBaseline='alphabetic';
      const m=ctx.measureText(str),s=m.actualBoundingBoxAscent||70;
      ctx.translate(x,y+h);ctx.scale(w/m.width,h/s);
      ctx.fillStyle=c;ctx.fillText(str,0,0);ctx.restore();
    }
    function dot(x,y,r,c){
      ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fillStyle=c;ctx.fill();
    }
    function curve(points,w,c){
      ctx.beginPath();for(const [x,y] of points)ctx.lineTo(x,y);
      ctx.lineJoin='round';ctx.lineCap='round';ctx.strokeStyle=c;ctx.lineWidth=w;ctx.stroke();
    }
    function team(league,code,x,y,w,h){
      const key=league+':'+code,i=sheet?.keys.indexOf(key)??-1;
      if(i<0||!logos?.naturalWidth){text(code,x+w*.04,y+h*.29,w*.92,h*.41,pale);return}
      const n=sheet.size;
      ctx.drawImage(logos,i%sheet.columns*n,Math.floor(i/sheet.columns)*n,n,n,x,y,w,h);
    }
    const word=(s,c,font)=>text(s,4,9,504,171,c,font);
    function game(item,ballpark){
      const {league,code,score,label,time}=item||{},hoops=league==='NBA';
      const a=hoops?'#761227':ballpark?'#034dab':'#0e377c',b=hoops?'#d8203b':'#1774e4';
      box(0,0,W,H,hoops?'#120e1a':navy);
      for(let i=0;i<7;i++)curve([[i*83-130,198],[i*83-50,0]],36,i%2?a:b);
      box(0,0,W,H,'rgba(4,12,34,.48)');
      if(!code){
        if(ballpark){
          team('MLB','TOR',4,25,212,142);
          text('TORONTO',228,37,239,21,ice);
          text('BLUE JAYS',222,73,263,69,pale,'900 96px Helvetica Neue, Arial, sans-serif');
          box(227,155,243,5,red);
        }else{
          text('MAPLE LEAF',43,28,424,48,pale);text('SQUARE',57,94,395,67,ice);
        }
        return;
      }
      box(0,0,W,37,hoops?red:blue);
      const line=label==='Final'?'FINAL':label==='Live'?'LIVE':label==='Projected'?'GAME DAY':
        label?.startsWith('Starts')?'STARTS '+time:(label||'GAME DAY').toUpperCase();
      text(league+'   /   '+line,112,9,288,21,pale);
      box(171,39,170,149,'rgba(0,12,30,.73)');
      for(const [c,x] of [[code,84],['TOR',428]]){
        team(league,c,x-72,46,144,97);text(c,x-40,152,80,28,pale);
      }
      text(score||'VS',score?180:217,87,score?152:78,score&&score.length>5?25:36,'#ffcf6b');
    }
    function label(id,item){
      switch(id){
        case tile.sam:
          text('SAM',22,3,469,37,'#ff212c','900 100px Arial, sans-serif');
          box(0,44,W,134,'#080a15');
          // Glass tubing rendered procedurally so the orange-red labels
          // and the channel letters stay still as the rings light up.
          text("THAT’S",201,102,109,7,'#fff5d0');
          text('ENTERTAINMENT',179,113,153,5,'#ffeecd');
          box(0,178,W,14,'#be1016');
          text('SAM THE RECORD MAN',22,181,468,8,'#fffdf4');break;
        case tile.marriott:
          // Slim red channel letters and a separate split M.
          curve([[15,144],[40,35],[63,135],[94,30],[120,145]],17,'#ff303a');
          curve([[32,30],[62,111],[84,35]],7,'#ff7779');
          text('MARRIOTT',142,53,365,81,'#ff3537','bold 100px Georgia, serif');break;
        case tile.arch:
          text('LA TOUR',0,60,62,48,pale);
          text('CN',67,29,69,113,pale,'bold 100px Helvetica Neue, sans-serif');
          text('TOWER',143,59,59,50,pale);
          box(218,35,2,112,ice);
          text('Ripley’s',237,35,62,65,'#ff414a','bold italic 100px Georgia,serif');
          text('AQUARIUM',303,34,201,77,pale,'900 100px Arial,sans-serif');
          text('OF CANADA',349,132,155,30,red);break;
        case tile.ocean:{
          const water=ctx.createLinearGradient(42,0,46,H);
          water.addColorStop(0,'#09c9e1');water.addColorStop(.6,'#0072b8');water.addColorStop(1,'#072954');
          box(0,0,W,H,water);
          ctx.save();ctx.transform(1,0,-.37,1,50,0);
          for(let j=0;j<23;j++)box(23*j,0,j%2?6:17,H,'rgba(91,242,255,.11)');
          ctx.restore();
          for(let j=0;j<35;j++){
            const x=(j*82)%526,y=80+53*Math.sin(j*2.7)+24*Math.cos(j/2);
            curve([[x,y],[x+8,y-2],[x+12,y]],2,j%3?ice:pale);
          }
          for(let j=0;j<38;j++){
            const x=j*14,h=11+8*Math.sin(j)+15*Math.cos(j/3);
            dot(x,188,11+h/3,'#063369');
            curve([[x,195],[x+5,H-h/2],[x+2,H-h]],5,j%4?'#127c91':'#ff7649');
          }
          // Two original silhouettes. The water caustic moves in the
          // shader, avoiding an animated canvas upload every frame.
          for(const [x,y,k] of [[167,84,1.1],[376,103,-.61]]){
            ctx.save();ctx.translate(x,y);ctx.scale(k,Math.abs(k));
            ctx.beginPath();ctx.moveTo(-110,0);ctx.quadraticCurveTo(-94,-25,-29,-19);
            for(const [a,b] of [[-1,-53],[7,-17],[69,-5],[109,-37],[87,-1],[100,27],[67,1],[7,14],[-37,10]])ctx.lineTo(a,b);
            ctx.closePath();ctx.fillStyle='#042f53';ctx.fill();
            curve([[-99,2],[-80,7],[-37,8],[-6,9],[24,7]],7,'#82cdd9');
            curve([[-55,1],[-6,39],[-21,1]],9,'#03355b');
            dot(-83,-7,2,pale);ctx.restore();
          }
          break;
        }
        case tile.mtcc:
          box(0,0,W,H,'#10294c');
          for(let j=0;j<8;j++)curve([[266+26*j,H],[393+26*j,1]],20,
            ['#075aa6','#00c6c5','#00a3d7','#842ec3'][j%4]);
          text('METRO TORONTO',21,26,275,32,ice);
          text('CONVENTION',18,66,267,39,pale);
          text('CENTRE',21,113,153,36,pale);
          box(22,165,126,4,'#ff4552');break;
        case tile.rogers: word('ROGERS CENTRE','#ff3038','bold 100px Arial, sans-serif');break;
        case tile.ripley:
          text('Ripley’s',5,9,139,62,red,'italic 900 100px Georgia, serif');
          curve([[153,52],[200,51],[219,23],[231,48],[266,57],[282,78],[246,76],[231,99],[226,78],[154,76]],6,ice);
          text('AQUARIUM',2,93,290,89,'#eafdff','900 100px Helvetica Neue, sans-serif');
          text('CANADA',301,119,207,60,red);break;
        case tile.jays: team('MLB','TOR',5,2,502,188);break;
        case tile.baseball: case tile.square:game(item,id===tile.baseball);break;
        case tile.arena:
          text('Scotiabank',3,13,327,161,pale,'900 100px Helvetica Neue, Arial, sans-serif');
          text('ARENA',341,54,166,117,pale);break;
        case tile.bank:
          box(0,0,W,H,'#eaf3ff');
          text('BMO',23,30,284,121,'#024f9c','bold 100px Georgia, serif');
          ctx.save();ctx.translate(413,96);ctx.scale(1.03,1);
          dot(0,0,80,'#e61935');curve([[-63,15],[-31,-25],[0,10],[31,-25],[63,15]],16,pale);ctx.restore();break;
        case tile.td:
          box(0,0,W,H,'#00a450');
          curve([[47,43],[359,43],[406,48],[427,66],[427,123],[397,143],[258,143],[258,77]],24,pale);
          box(131,40,63,115,pale);break;
        case tile.life:
          word('CANADA LIFE','#ff3f49','bold 100px Georgia, serif');break;
        case tile.tower:word('CN TOWER',pale);break;
        case tile.royal:word('ROYAL YORK','#ffde98','bold 100px Georgia, serif');break;
        case tile.well:
          box(0,0,W,H,'#19383b');text('The Well',65,47,382,94,pale,'100px Georgia, serif');
          box(25,18,460,3,'#afb880');box(25,171,460,3,'#afb880');break;
        case tile.arts:
          box(0,0,W,H,'#fe704e');for(let i=0;i<10;i++)dot(50*i,123+38*Math.cos(i*1.52),42,'#e63368');
          text('ART AFTER DARK',32,36,445,48,navy);text('TORONTO',165,130,192,26,pale);break;
        case tile.festival:
          box(0,0,W,H,'#170936');for(let i=0;i<13;i++)box(i*42,121+41*Math.sin(i),31,126,['#1764e4','#aa45fb','#f94088'][i%3]);
          text('JAZZ',44,21,420,62,'#ffd262');text('TORONTO',100,141,310,25,pale);break;
        case tile.records:
          box(0,0,W,H,'#124187');
          ctx.save();ctx.scale(2.025,1);dot(110,73,89,'#070e23');dot(110,73,48,'#fa7354');dot(110,73,7,pale);ctx.restore();
          text('ON AIR',52,131,406,45,pale);break;
        case tile.city:case tile.park:
          box(0,0,W,H,id===tile.park?'#152a54':'#3268bb');
          dot(345,86,78,id===tile.park?'#ff9867':'#ffda7c');
          for(let i=0;i<27;i++)box(i*20,105+36*Math.sin(i*2.36),19,130,'#071a32');
          box(305,22,6,154,navy);box(290,55,36,9,navy);box(295,64,26,7,navy);
          text(id===tile.park?'LAKE ONTARIO':'TORONTO',23,31,230,29,pale);break;
        case tile.pwc:
          for(const [x,y,w,h,c] of [[295,12,126,61,'#fe9933'],[260,35,194,43,'#f46f26'],[234,55,168,35,'#e64821']])box(x,y,w,h,c);
          text('pwc',8,91,475,69,pale,'900 100px Georgia,serif');break;
        case tile.telus:
          curve([[26,51],[80,96],[138,49],[221,8]],10,'#80ef44');
          curve([[92,26],[8,85],[23,108],[134,107]],7,'#ad89f6');
          text('TELUS',141,81,352,82,pale);break;
        case tile.rbc:
          box(0,0,W,H,blue);text('RBC',31,40,450,117,pale,'bold 100px Georgia,serif');break;
        case tile.tiff:
          box(0,0,W,H,'#15131e');text('tiff',28,31,125,107,'#ff7735','900 110px Arial, sans-serif');
          text('LIGHTBOX',179,77,305,55,pale);break;
        case tile.wales: case tile.alex:
          box(0,0,W,H,'#481524');box(0,0,W,6,'#ffac49');box(0,H-6,W,6,'#ffac49');
          text(id===tile.wales?'PRINCESS OF WALES':'ROYAL ALEXANDRA',24,57,464,78,'#ffe8b7','bold 100px Georgia, serif');break;
        case tile.quay:
          text('Harbourfront',6,15,499,65,pale);text('Centre',7,97,246,77,pale);text('235',385,114,118,49,ice);break;
        case tile.redpath:
          text('Redpath',10,2,484,124,'#ff3738','italic bold 100px Georgia, serif');
          text('S U G A R',147,141,214,46,'#ff6340');break;
        case tile.cyan:
          box(0,0,W,H,'#054082');
          for(let i=0;i<5;i++)curve([[0,118+i*10],[107,42+i*10],[301,53+i*12],[W,97+i*12]],5,'#286dcb');
          team('MLB','TOR',20,48,470,93);break;
        case tile.corner:
          box(0,0,W,H,'#c61e40');text('ROGERS',56,57,400,71,pale);break;
        default:{
          const hues=['#fb6b4f','#6643b6','#47bcbd','#3155a2','#fd9b42'];
          box(0,0,W,H,'#0d2038');for(let i=0;i<13;i++)curve([[i*47-98,H],[i*47-33,96],[i*47,0]],30,hues[(i+id)%5]);
          break;
        }
      }
    }
    return function(id,item){
      ctx.save();ctx.clearRect(0,0,W,H);
      ctx.translate(margin,margin);ctx.scale(1-margin*2/W,1-margin*2/H);
      label(id,item);ctx.restore();
    };
  }
  // Use the same home event and verified result as the speech bubble. Omit
  // old fixtures once their board period ends and never invent a score.
  function fixtures(choices){
    return [true,false].map(park=>{
      const found=choices.find(c=>c.row.park===park&&c.row.code);
      if(!found)return null;
      const {row,state}=found;
      return {league:row.league,code:row.code,time:row.time,label:state.label,
        score:state.stale?'':state.score||''};
    });
  }
  async function atlas(gl){
    const sheet=typeof Crests==='undefined'?null:Crests.large||Crests;
    const logos=new Image();
    if(sheet){logos.src=sheet.png;try{await logos.decode()}catch{/* Fall back to team codes. */}}
    const canvas=document.createElement('canvas');
    canvas.width=W;canvas.height=H;
    const draw=graphics(canvas.getContext('2d'),sheet,logos);
    const target=gl.TEXTURE_2D,tex=gl.createTexture();
    const bind=()=>{gl.activeTexture(gl.TEXTURE9);gl.bindTexture(target,tex)};
    bind();
    gl.texParameteri(target,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(target,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.texParameteri(target,gl.TEXTURE_MAX_LEVEL,4);
    gl.texParameteri(target,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(target,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.texStorage2D(target,5,gl.RGBA8,W*cols,H*rows);
    function paint(id,fixture){
      draw(id,fixture);
      gl.texSubImage2D(target,0,(id%cols)*W,Math.floor(id/cols)*H,gl.RGBA,gl.UNSIGNED_BYTE,canvas);
    }
    for(let id=0;id<cols*rows;id++)paint(id,null);
    gl.generateMipmap(target);
    let previous='',last;
    return slate=>{
      if(last===slate)return previous;
      const key=JSON.stringify(slate||[]);
      last=slate;
      if(previous!==key){
        previous=key;bind();
        paint(tile.baseball,slate?.[0]);paint(tile.square,slate?.[1]);
        gl.generateMipmap(target);
      }
      return previous;
    };
  }

  function geometry(frame){
    const white=0xfff9ea,rail=0x687d93,ink=0x142335,cyan=0x70dbff,navy=0x13214a;
    function panel(s,t,u,v,z,w,h,start=0,end=1){
      s.panel(u,v,z,w,h,32+tile[t],start,end);
    }
    // The Gardiner pylon is a continuous LED belt with round ends. A
    // separate black channel-letter header sits above the 9.4 m display.
    const post=frame(-51,215,106);
    post.box(0,0,0,5.1,4.5,.8,rail);
    post.box(0,0,.8,3.8,3.9,21.1,0x566999,8);
    for(let z=2;z<22;z+=1.65)post.box(0,0,z,3.9,4,.09,0x222b4c,8);
    for(let k=0;k<18;k++){
      const u=3.9+.365*k;
      post.box(0,0,21.42+k*.274,u,3.98,.287,0x303c67,8);
    }
    const r=2.14,half=8.38,z=26.68;
    post.box(0,0,z-.48,2*half,2*r,11.53,navy);
    for(const side of [106,286]){
      const s=frame(-51,215,side);
      s.rect(0,1.98,.92,.31,20.78,0x6ea4ff,1);
      for(const u of [-1.76,1.76])s.rect(u,2.018,1.2,.075,20.5,0x5568ff,1);
      s.glow(0,2.35,22,11,0x5645fc);
      for(let i=0;i<26;i++)for(const dir of [1,-1]){
        s.rect(dir*(i*.186),2.005,21.49+i*.18,.32,.32,0x7dacff,1);
      }
      panel(s,'jays',0,2.025,22.06,4.9,4.06);
      s.rect(0,r+.02,36.,2*half,1.82,0x080f21,8);
      panel(s,'rogers',0,r+.05,36.16,16.48,1.39);
      panel(s,'baseball',0,r+.04,z,2*half,9.35);
      for(const h of [26.21,26.51,37.81])s.rect(0,r+.03,h,2*half,.088,0x699bff,1);
      s.glow(0,r+.46,31,14,0x2379ff);
      s.glow(0,r+.22,24,6,0x6650fe);
      // Semicircular end of this face shared with the opposite face.
      const [x,y]=s.point(half,0,0);
      const width=2*r*Math.tan(Math.PI/24);
      for(let j=0;j<12;j++){
        const slice=frame(x,y,side+7.5+15*j);
        slice.rect(0,r,z-.48,width+.012,11.6,navy);
        panel(slice,'cyan',0,r+.026,z,width+.011,9.35,j/12,(j+1)/12);
        for(const h of [26.21,26.51,37.81])slice.rect(0,r+.031,h,width+.012,.089,0x699bff,1);
        for(let n=0;n<2;n++)slice.floor(0,r/2,n?37.8:z-.47,width+.012,r,0x22345f);
      }
    }
    // Mounted on the fixed outfield wall, below the paths of all four
    // roof leaves. Each tangent strip samples one part of the same word.
    for(const side of [18,106]){
      const radius=side===18?111.2:109.6,N=28,arc=.589;
      for(let j=0;j<N;j++){
        const a=side+arc*((j+.5)/N-.5)*180/Math.PI;
        const angle=a*Math.PI/180;
        const s=frame(-166.75+radius*Math.sin(angle),114.5+radius*Math.cos(angle),a);
        const width=2*radius*Math.tan(arc/(2*N));
        s.box(0,-1.64,34.7,width+.082,3.28,8.25,0xadb9c3);
        s.rect(0,.02,35.12,width+.03,7.41,0xc4ccd1,8);
        s.rect(0,.06,42.65,width+.03,.46,0x86c7ff,7);
        s.rect(0,.04,35.4,width+.02,.17,0x6c788c);
        panel(s,'rogers',0,.23,36.04,width+.006,5.8,j/N,(j+1)/N);
        if(j%4===2)s.glow(0,1.,39.,11,0xff1023);
      }
    }
    // John Street, looking south from Front. Beyond its flared white
    // supports, the narrow overhead wordmark stays separate from the LED.
    const john=frame(0,0,196);
    panel(john,'ocean',83,168.84,6.56,18.95,4.16);
    john.box(83,168.02,11.02,18.5,.43,1.49,0x304359);
    panel(john,'arch',83,168.37,11.08,18.35,1.38);
    john.glow(83,169.36,8.43,13,0x179aff);
    const mtcc=frame(13.584,-188.444,196);
    panel(mtcc,'mtcc',0,0,5.85,13.6,5.1);
    mtcc.glow(0,.32,8.2,8,0x76d6ff);
    // Toronto Marriott. Follow the stationary wall with the same tangents
    // as the blue glass, keeping the red sign off the roof mechanism.
    for(let i=0;i<6;i++){
      const a=216+(i+.5)*2.5;
      const hotel=frame(-166.75,114.5,a);
      const half=113.65*Math.tan(Math.PI/144);
      hotel.rect(0,113.45,28.49,half*2,5.35,0x1c3449,8);
      panel(hotel,'marriott',0,113.62,28.66,half*2+.015,5,i/6,(i+1)/6);
      if(i%2)hotel.glow(0,114,31,8,0xff222b);
    }
    const gate=frame(-166.75,114.5,246);
    gate.box(-7,113.07,17.3,7.,1,10.12,0x073776,8);
    panel(gate,'jays',-7,113.62,19.05,6.8,6.33);
    gate.rect(-7,113.64,17.58,6.8,.16,0x76cdff,1);
    gate.glow(-7,114,21,10,0x489cff);
    // TD Terrace has four displays. The east one sits lower, directly
    // above the upper two-storey inlet. Keep the folding crown legible.
    for(const [side,front,z] of [[16,21.35,213],[196,21.35,213],
        [106,29.34,200.3],[286,27.89,213]]){
      const terrace=frame(202.19,-288.92,side);
      const depth=side%180===16?.69:5.35;
      terrace.box(0,front-depth/2,z-.15,11.15,depth,11.15,0x1f4850,8);
      panel(terrace,'td',0,front+.11,z,10.85,10.85);
      terrace.glow(0,front+.33,z+5.44,15,0x00ff80);
    }

    // Approximate envelope of the glazed entry, white canopy and stairs.
    const foyer=frame(0,0);
    foyer.box(-2,13,.03,33,16,9.4,0x617690);
    for(let i=0;i<14;i++){
      let u=-17.6+2.37*i,v=21.+.15*Math.cos(i/3);
      foyer.rect(u,v+.28,1.3,2.15,6.9,i%4===2?0xfac777:0xdba66c,1);
      foyer.rect(u,v+.33,4.4,2.35,.28,0x5d6573);
      foyer.rect(u+.98,v+.35,.8,.17,7.7,0x476281);
      foyer.glow(u,22.5,3.,5,0xffab61);
    }
    for(let j=-17;j<=17;j++){
      const y=23.1+1.46*Math.cos(j*.116);
      foyer.box(j-2,y,8.34,1.02,8.3,1.03,0xb5c5cf,8);
      foyer.box(j-2,y+4.17,8.28,1.03,.15,1.02,0xb0c5d8,7);
      if(j%2===0)foyer.box(j-2,y+4.34,8.44,.51,.21,.43,0xffebd5,1);
    }
    foyer.box(-2,25.9,8.27,36,.31,.22,0xffeed1,1);
    foyer.box(-2,20.8,9.4,29,1.2,4.,0x2c3d53,8);
    panel(foyer,'tower',-2,21.49,9.87,19.5,2.94);
    for(let i=0;i<10;i++){
      foyer.box(-2,26.3+.72*i,.04,25,.76,.11*(10-i),0x94a5b5,8);
      foyer.box(-2,26.7+.72*i,.11*(10-i),25,.09,.07,0xaaa294,7);
      for(const u of [-14,10]){
        foyer.box(u,26.4+.72*i,.11*(10-i),.39,.79,.18,0xffc880,1);
      }
    }
    for(const u of [-15,11]){
      for(const v of [36,45,54,63]){
        foyer.box(u,v,0,.36,.36,1.4,0x374352);
        foyer.box(u,v,1.28,.52,.52,.34,0xffd9a4,1);
        foyer.glow(u,v,1.42,6,0xffb062);
      }
    }
    // Aquarium orientation is fixed to Bremner. A street-facing sign on
    // its own support is independent of the glass curtain wall.
    const aq=frame(76.0738,8.0827);
    aq.box(-36,46,0,2,1.25,9,0xb9ccd8,8);
    aq.box(-36,46,7,6.2,1.6,8.7,0xdde4ed,7);
    aq.rect(-36,46.88,7.42,5.58,7.46,0x167cd4,4);
    aq.glow(-36,47.4,10,10,0x29b0f9);
    aq.rect(-36,46.92,13.85,5.62,.66,0xff4e53,1);
    for(let i=0;i<5;i++){
      aq.floor(-28,44+i*1.5,.18,8,.32,0xffdbad,1);
    }
    // Sign boxes follow the two non-parallel aquarium walls. A slight
    // standoff keeps the lettering clear of the ends of the stepped roof.
    for(const [s,u,v,z,w,h] of [[aq,6.,39.95,10.1,23.,4.8],
        [frame(76.0738,8.0827,113),4.,48.13,7.18,19.,4.24]]){
      s.box(u,v-.84,z-.14,w+.34,1.83,h+.34,0x4e616f);
      s.rect(u,v+.1,z-.04,w+.16,h+.14,0x243246,8);
      panel(s,'ripley',u,v+.22,z,w,h);
      s.glow(u-2,v+.31,z+h*.45,h*1.8,0xf8ece1);
      s.glow(u+6,v+.31,z+h*.25,h*1.4,0xff2637);
    }
    // Split the illumination along the roof lip into individual downlights.
    for(let i=0;i<7;i++){
      const x=-15+i*8;
      aq.rect(x,39.75,8.8,.89,.19,0xffefd1,1);
      aq.glow(x,40.3,8.67,4.1,0xffd198);
    }
    const bridge=frame(-89.4,-42.4,15.8);
    for(const side of [-1,1]){
      const x=6.56*side;
      bridge.rect(x,.1,10.58,.1,1,rail);
      bridge.box(x,0,11.45,.14,52.3,.3,0x519ae4,1);
      for(let i=-5;i<=5;i++){
        bridge.box(x,5.2*i,10.36,.26,.28,3.13,rail);
        bridge.box(x,5.2*i,13.5,.47,.52,.31,0xbfdfff,1);
        bridge.glow(x,5.2*i,13.7,4.64,0x5dbfff);
      }
    }
    // The Office signs belong to their own towers, independently of the
    // game on the screen across the street.
    for(const [s,tag,u,v,z,w,h] of [
      [frame(394,-65),'pwc',16.8,19.2,107.,13.,8.7],
      [frame(500,-98),'telus',10.,22.2,124.,23.,6.22]
    ]){
      s.box(u,v-1.35,z-.24,w+.52,2.91,h+.52,0x263849);
      panel(s,tag,u,v+.17,z,w,h);
      s.glow(u,v+.6,z+h*.5,11,0xb6c2fc);
    }
    // City screens use original Toronto art. The blade and fascia have
    // separate faces. Hard cuts in a ten-second loop are fenced to the LEDs.
    function screen(s,u,v,z,w,h,key){
      s.box(u,v-.56,z-.28,w+.64,1.22,h+.53,0x263249);
      s.rect(u,v+.069,z-.11,w+.24,h+.22,0x071228,8);
      panel(s,key,u,v+.103,z,w,h);
      s.glow(u,v+1,z+h*.44,Math.min(35,Math.max(6,h*1.5)),0x407aff);
    }
    const well=frame(-549,-19,17),spadina=frame(-549,-19,107);
    screen(well,-52,-8,5,25,3.66,'well');
    screen(spadina,43,-19.2,5,13.9,3.66,'arts');
    // A rounded, continuous corner at Front and Spadina.
    screen(well,-31.6,-8,5,16.46,3.66,'arts');
    screen(spadina,14.46,-20.4,5,8.2,3.66,'records');
    const [wx,wy]=well.point(-23.0,-10.3,0);
    for(let i=0;i<8;i++){
      const s=frame(wx,wy,17+(i+.5)*11.25);
      panel(s,'loop',0,2.425,5,.49,3.66,i/8,(i+1)/8);
    }
    const [bx,by]=well.point(-81,-6,0);
    for(const side of [107,287])screen(frame(bx,by,side),0,.41,7.8,2.93,4.45,'records');

    // The square opens toward the south-east. Panels face the intersection.
    const yd=frame(499,-1529,16.5),west=frame(499,-1529,106.5);
    screen(yd,35,-8.3,13,47,19,'festival');
    screen(yd,35,-8.3,34,46,8.1,'city');
    screen(yd,-26,-22.6,14.9,27,24.9,'records');
    screen(yd,-32,-7.1,5.4,27,8.35,'park');
    screen(west,23,-9.43,12,26,14,'park');
    const [rx,ry]=yd.point(-17,-14.8,0);
    for(let j=0;j<24;j++){
      const s=frame(rx,ry,-75+(j+.5)*11.25+16.5);
      s.rect(0,5.83,1,1.19,29,0x1a2339);
      panel(s,'loop',0,5.93,4,1.185,25,j/24,(j+1)/24);
      s.floor(0,2.96,30,1.17,5.94,0x354458);
    }
    const eaton=frame(499,-1529,196.5);
    screen(eaton,36,-17,15,34,23,'arts');
    screen(west,-40,-13.5,14,30,19,'night');
    screen(yd,36,-8.3,7.2,47,5.2,'corner');
    screen(frame(499,-1529,-73.5),62,-109,22.42,10.36,27.43,'corner');

    // Sam the Record Man, two separate housings facing west over the
    // square at 277 Victoria. Angle and height follow the roof at u=116.
    const sam=frame(499,-1529,-73.5);
    for(const u of [7.7,15.55]){
      for(const dx of [-2.7,2.7]){
        sam.box(u+dx,-117.24,49.75,.26,.34,9.93,rail);
        sam.box(u+dx,-119.61,50,.36,5.3,.25,rail);
        sam.box(u+dx,-121.82,50,.25,.31,4.14,rail);
      }
      sam.box(u,-117.06,51.54,7.71,.55,8.59,0x141929,8);
      for(const z of [60.31,61.88])sam.box(u,-117.01,z,7.4,.18,.135,0x475264);
      panel(sam,'sam',u,-116.67,51.57,7.66,11.02);
      sam.glow(u,-116.26,61.3,8.3,0xff0911);
      sam.glow(u,-116.15,56.3,9.9,0xffad97);
    }

    const king=frame(-210,-448);
    for(const [u,v,w,key] of [[-30,-5.6,38,'tiff'],[50,-7,39,'wales'],[160.5,-8,29,'alex']]){
      king.box(u,v-1.2,4.78,w+1,5.1,.49,rail,8);
      screen(king,u,v+1.24,5.15,w,2.42,key);
      for(let j=-w/2+1;j<w/2;j+=1.5){
        king.box(u+j,v+1.26,4.81,.34,.32,.12,key==='tiff'?cyan:0xffcf8a,1);
      }
    }
    for(const side of [-1,1])for(let j=0;j<4;j++)
      king.rect(-30+side*(16.1+j*.58),-5.36,7.9,.19,9.,[0xff6e31,0xffbe48,0xf92863,0x4482f8][j],1);
    const harbour=frame(332,410,106);
    screen(harbour,2,32.75,7.3,21,5.75,'quay');
    const sugar=frame(1370,4,-63.5);
    sugar.box(-61,60.6,31,35,1.4,.52,rail);
    for(let i=-3;i<=3;i++)sugar.box(-61+i*5.55,60.63,31,.33,.31,12.3,rail);
    panel(sugar,'redpath',-61,61.64,32.1,34.,10.4);
    sugar.glow(-61,62,37,21,0xe81828);
  }
  return {sites,atlas,fixtures,geometry,tile,aquarium,entrance,terrace};
})();
if(typeof module!=='undefined')module.exports=Marquees;
