// Model data and WMO codes: https://open-meteo.com/en/docs
// Query only the fixed camera location. Never request the viewer's position.
const TorontoFeed=(()=>{
  const maxAge=45*60000;
  const units={
    temperature_2m:'°C', weather_code:'wmo code', precipitation:'mm', rain:'mm',
    showers:'mm', snowfall:'cm', cloud_cover:'%', wind_speed_10m:'km/h',
    wind_direction_10m:'°', wind_gusts_10m:'km/h', visibility:'m', snow_depth:'m'
  };
  const url='https://api.open-meteo.com/v1/forecast?latitude=43.6426&longitude=-79.3871'+
    '&current='+Object.keys(units).join(',')+'&timezone=UTC&timeformat=unixtime';

  // These thresholds select an illustration. They are not weather warnings.
  // Convert the preceding interval totals to hourly rates so that 0.5 cm
  // over 15 minutes gets the same visual treatment as 2 cm over an hour.
  function classify(c){
    const code=c.weather_code;
    const wind=c.wind_speed_10m, gust=c.wind_gusts_10m;
    const factor=3600/c.interval;
    const snow=c.snowfall*factor;
    const rain=(c.rain+c.showers)*factor;
    if([96,99].includes(code))return 'hail';
    if([95,97].includes(code))return 'thunder';
    if([56,57,66,67].includes(code))return 'freezing';
    if(snow>0 && rain>0)return 'mix';
    if([71,73,75,77,85,86].includes(code)||snow>0){
      if(code===75||code===86||snow>=2||wind>=35||gust>=55)return 'blizzard';
      return code===73||snow>=.5?'snow':'flurries';
    }
    if(code===65||code===82||Math.max(rain,c.precipitation*factor)>=7.5)return 'downpour';
    if([51,53,55].includes(code))return 'drizzle';
    if([61,63,80,81].includes(code)||rain>0)return 'rain';
    if(code===45||code===48||c.visibility<1000)return 'fog';
    if(c.visibility<5000)return 'haze';
    if(wind>=35||gust>=55)return 'wind';
    return code===3?'overcast':code===2?'partly':'clear';
  }

  function parse(data,now=Date.now()){
    const c=data?.current, u=data?.current_units;
    if(!c||!u||u.time!=='unixtime'||u.interval!=='seconds'||
       !Number.isSafeInteger(c.time)||!(c.interval>0 && c.interval<=3600 && Number.isInteger(c.interval))){
      throw Error('Invalid weather timestamp');
    }
    const time=c.time*1000;
    if(time<now-maxAge||time>now+5*60000)throw Error('Weather timestamp outside the live window');
    for(const [key,unit] of Object.entries(units)){
      if(key==='snow_depth' && c[key]==null)continue;
      if(u[key]!==unit||!Number.isFinite(c[key])||(key!=='temperature_2m'&&c[key]<0)){
        throw Error('Invalid weather field: '+key);
      }
    }
    if(c.cloud_cover>100||c.wind_direction_10m>360||c.temperature_2m< -90||c.temperature_2m>65||
       ![0,1,2,3,45,48,51,53,55,56,57,61,63,65,66,67,71,73,75,77,80,81,82,85,86,95,96,97,99].includes(c.weather_code)){
      throw Error('Weather values outside the supported range');
    }
    return {kind:classify(c),temperature:c.temperature_2m,time,wind:c.wind_speed_10m,
      direction:c.wind_direction_10m,gust:c.wind_gusts_10m,cloud:c.cloud_cover/100,
      visibility:c.visibility,depth:c.snow_depth??null};
  }

  async function read(signal){
    const response=await fetch(url,{signal,cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer'});
    if(!response.ok)throw Error('Weather service returned '+response.status);
    return parse(await response.json());
  }
  return {read,parse,maxAge};
})();
if(typeof module!=='undefined')module.exports=TorontoFeed;
