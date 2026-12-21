(() => {
 const setting=window.SPARKFORGE_CONFIG?.apiBase||"";
 const enabled=setting==="same-origin"||/^https:\/\//i.test(setting)||/^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/i.test(setting);
 const base=setting==="same-origin"?"":setting.replace(/\/$/,"");
 const key="sparkforge-session:"+base+":"+location.pathname.replace(/[^/]*$/,"");
 function token(){return sessionStorage.getItem(key)||""}
 async function request(route,body,method){if(!enabled)throw Error("Shared account backend is not configured. Local demo mode is available.");const t=token();const options={method:method||(body?"POST":"GET"),headers:{...(body?{"Content-Type":"application/json"}:{}),...(t?{Authorization:"Bearer "+t}:{})},...(body?{body:JSON.stringify(body)}:{})};const response=await fetch(base+"/api/"+route,options);let data;try{data=await response.json()}catch{throw Error("Backend did not return JSON. Check config.js and CORS.")}if(!response.ok)throw Error(data.error||"Backend request failed");return data}
 window.SparkAuth={enabled,request,async session(){if(!enabled||!token())return null;try{return await request("session")}catch(e){sessionStorage.removeItem(key);return null}},async authenticate(mode,body){const r=await request(mode,body);sessionStorage.setItem(key,r.token);return r.user},async logout(){try{if(token())await request("logout",{})}finally{sessionStorage.removeItem(key)}}};
})();
