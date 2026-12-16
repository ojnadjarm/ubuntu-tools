/* Sites screen: the project tiles, then every web site on this machine, grouped mine / moodle / metrics / other units. */
import {esc,pill,cell,table,stat,when,ago} from "../core/fmt.js";
import {getJSON} from "../core/api.js";
import {copyText} from "../ui/copy.js";
var COPY='<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><rect x="5" y="5" width="9" height="9" fill="none" stroke="currentColor"/><path d="M11 3V2H2v9h1" fill="none" stroke="currentColor"/></svg>';
function name(s){var n=s.url?'<a href="'+esc(s.url)+'" target="_blank" rel="noopener">'+esc(s.name)+'</a>':esc(s.name);
  return s.login?'<span class="sn">'+n+'<button class="skey" type="button" data-login="'+s.port+'" data-site="'+esc(s.name)+'" title="See test user credentials" aria-label="See test user credentials">Test login</button></span>':n;}
export function render(grid,D){
  var sites=D.sites||[],groups=[["mine","wide"],["moodle","half roomy"],["metrics","half roomy"],["other","wide","other units"]],i=0,h="";
  (D.projects||[]).forEach(function(p){h+=project(p,i++);});
  groups.forEach(function(g){
    var list=sites.filter(function(s){return s.group===g[0];});
    if(g[0]==="mine"&&D.voice_url){var dash=sites.filter(function(s){return s.port===19998;})[0]||{};list=list.concat([{name:"Voice training",what:"read prompts aloud so the Eye learns your voice · open the https link, the mic needs it",url:D.voice_url,state:dash.state||"up",uptime:"",tls:true}]);}
    var rows=list.map(function(s){
      var host=s.host||(s.url?s.url.replace(/^https?:\/\//,"").replace(/\/$/,""):"");
      return '<tr><td class="n">'+name(s)+'</td><td class="w">'+esc(s.what)+'</td><td class="u">'+(s.url?'<a href="'+esc(s.url)+'" target="_blank" rel="noopener">'+esc(host)+'</a>':"")+'</td><td>'+pill(s.state)+(s.why?' <span class="k">'+esc(s.why)+'</span>':"")+'</td><td class="a">'+(s.ms!=null?(s.ms<100?s.ms+" ms · ":(s.ms/1000).toFixed(1)+" s · "):"")+esc(s.uptime)+(s.tls?" · https":"")+'</td></tr>';}).join("");
    var n=list.length;
    h+=cell(g[1]+" tap","sites · "+(g[2]||g[0]),"<s>"+n+(n===1?" site":" sites")+"</s>",table([["name"],["what","w"],["tailnet url","u"],["state"],["up","a"]],rows,"nothing listening"),i++);
  });
  return h;
}
function row(k,v){return '<div class="crow"><span class="k">'+k+'</span><code>'+esc(v)+'</code><button class="btn ghost" type="button" data-copy="'+esc(v)+'" aria-label="copy '+k+'" title="copy '+k+'">'+COPY+'</button></div>';}
/* The test login modal: site name, user and password each with a copy button; Close, Esc and a backdrop tap close it. */
function modal(site,c,from){
  var el=document.createElement("div");el.className="cfm creds";
  el.innerHTML='<div class="card" role="dialog" aria-modal="true" aria-labelledby="credt"><span class="k">test user credentials</span><h2 id="credt">'+esc(site)+'</h2>'
    +row("user",c.user)+row("password",c.password)+'<div class="acts"><button class="btn ghost" type="button" data-no>Close</button></div></div>';
  var bs=[].slice.call(el.querySelectorAll("button"));
  function close(){el.classList.remove("on");setTimeout(function(){el.remove();},200);if(from&&from.isConnected)from.focus();}
  el.addEventListener("click",function(e){e.stopPropagation();var cp=e.target.closest("[data-copy]");
    if(cp){var h=cp.innerHTML;copyText(cp.dataset.copy).then(function(){cp.textContent="copied";},function(){cp.textContent="failed";}).then(function(){setTimeout(function(){cp.innerHTML=h;},1500);});}
    else if(e.target===el||e.target.closest("[data-no]"))close();});
  el.addEventListener("keydown",function(e){e.stopPropagation();
    if(e.key==="Escape"){e.preventDefault();close();}
    else if(e.key==="Tab"){var i=bs.indexOf(document.activeElement);bs[(i+(e.shiftKey?-1:1)+bs.length)%bs.length].focus();e.preventDefault();}});
  document.body.appendChild(el);bs[bs.length-1].focus();requestAnimationFrame(function(){el.classList.add("on");});
}
export function click(e){
  var b=e.target.closest("[data-login]");if(!b)return;
  getJSON("/api/sites/login?port="+b.dataset.login).then(function(c){modal(b.dataset.site,c,b);},function(){b.textContent="no login";});
  return true;
}
