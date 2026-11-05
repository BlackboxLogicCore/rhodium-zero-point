// Executes actual candidate JS with a minimal DOM/fetch fixture; no browser or model.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert/strict');
function element() {
  return {textContent:'',value:'',checked:false,disabled:false,children:[],events:{},
    classList:{add(){},remove(){}}, appendChild(x){this.children.push(x);},
    addEventListener(name,fn){this.events[name]=fn;}};
}
async function main(){
  const nodes={},requests=[];
  const get=id=>nodes[id]||(nodes[id]=element());
  get('config').textContent=JSON.stringify({csrf:'PUBLIC-FIXTURE-ONLY'});
  const quick=element();quick.dataset={goal:'Status'};
  const context=vm.createContext({window:{},
    document:{getElementById:get,createElement:element,querySelectorAll:()=>[quick]},
    setInterval(){},
    fetch:async(url,options)=>{requests.push({url,options});return {ok:true,status:200,json:async()=>url==='/api/status'?{mama:'FIXTURE',phone_link:'FIXTURE',last_status:'FIXTURE'}:{text:'Öffentliche Fixture.',status:'FIXTURE_ONLY'}};}
  });
  vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),context);
  await vm.runInContext("send('erste öffentliche Testfrage')",context);
  get('local_model').checked=true;
  await vm.runInContext("send('zweite öffentliche Testfrage')",context);
  await vm.runInContext("send('Status','rules')",context);
  const bodies=requests.filter(x=>x.url==='/api/chat').map(x=>JSON.parse(x.options.body));
  assert.deepEqual(bodies.map(x=>x.mode),['rules','local_model','rules']);
  assert.deepEqual(bodies.map(x=>x.message),['erste öffentliche Testfrage','zweite öffentliche Testfrage','Status']);
  // Also execute the actual registered quick-button callback.
  quick.events.click();
  await new Promise(resolve=>setImmediate(resolve));
  const last=requests.filter(x=>x.url==='/api/chat').at(-1);
  assert.equal(JSON.parse(last.options.body).mode,'rules');
  assert.equal(last.options.headers['X-Rhodium-CSRF'],'PUBLIC-FIXTURE-ONLY');
  console.log(JSON.stringify({status:'PASS_FRONTEND_FIXTURE_ONLY',requests:4,default_mode:'rules',explicit_model_mode:true,quick_buttons_keep_rules:true,real_browser:false,real_model:false}));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
