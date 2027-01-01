/* MASTER: configuração de WhatsApp com provedores independentes */
(function(){
'use strict';
var id='edp-whatsapp-provider-v1500', busy=false;
function allowed(){return /\/(logs-sistema|configuracoes)\/?$/.test(location.pathname)&&/\bMASTER\b/.test(document.body.innerText||'')&&/(Config\. Global|Logs e erros|Atualizações)/i.test(document.body.innerText||'');}
async function invoke(action,fields){
 const token=localStorage.getItem('escala-facil.auth-token')||'';
 const res=await fetch('/api/whatsapp-provider-v1500.php',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json','Accept':'application/json','Authorization':'Bearer '+token},body:JSON.stringify(Object.assign({action:action},fields||{}))});
 const b=await res.json();if(!res.ok||b.error)throw new Error((b.error&&b.error.message)||'HTTP '+res.status);return b.data;
}
function render(){
 let old=document.getElementById(id);if(!allowed()){if(old)old.remove();return;}if(old)return;
 let box=document.createElement('section');box.id=id;box.style.cssText='margin:12px 0;padding:16px;border:1px solid #c5d1e6;border-radius:12px;background:#fff;color:#182239;font:14px system-ui,sans-serif;max-width:720px';
 box.innerHTML='<h3 style="margin:0 0 8px;font-size:18px">WhatsApp — provedor ativo</h3><div id="edp-wp-active" style="font-weight:700;color:#244c8b">Carregando...</div><p style="margin:8px 0 14px">Alterne manualmente entre Evolution e WAHA. Somente uma API responde por vez.</p><details><summary style="cursor:pointer;font-weight:600">Configurar WAHA</summary><label style="display:block;margin-top:10px">URL HTTPS<input id="edp-wp-url" placeholder="https://api.exemplo.com.br" style="display:block;width:100%;box-sizing:border-box;padding:8px;border:1px solid #b5bdcb;border-radius:6px"></label><label style="display:block;margin-top:8px">Sessão<input id="edp-wp-session" placeholder="default" style="display:block;width:100%;box-sizing:border-box;padding:8px;border:1px solid #b5bdcb;border-radius:6px"></label><label style="display:block;margin-top:8px">Chave da API (não exibida após salvar)<input id="edp-wp-key" type="password" autocomplete="new-password" placeholder="Digite a chave WAHA" style="display:block;width:100%;box-sizing:border-box;padding:8px;border:1px solid #b5bdcb;border-radius:6px"></label><div style="display:flex;flex-wrap:wrap;gap:8px;margin:12px 0"><button data-act="save">Salvar WAHA</button><button data-act="register">Registrar webhook WAHA</button></div></details><div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:8px"><button data-act="status">Consultar WAHA</button><button data-act="activate_waha">Ativar WAHA</button><button data-act="activate_evolution">Voltar para Evolution</button></div><pre id="edp-wp-result" role="status" aria-live="polite" style="white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f5fa;padding:10px;border-radius:8px;max-height:180px;overflow:auto">Configure a WAHA e conecte o QR no dashboard.</pre>';
 var root=document.querySelector('main')||document.querySelector('[role=main]')||document.querySelector('#root');
 if(root)root.prepend(box);else return;
 for(const button of box.querySelectorAll('button'))button.style.cssText='padding:9px 12px;cursor:pointer;border:1px solid #b7c6dc;border-radius:7px;color:#1d3961;background:#eef4fb;font-weight:600';
 const url=box.querySelector('#edp-wp-url'),session=box.querySelector('#edp-wp-session'),key=box.querySelector('#edp-wp-key'),output=box.querySelector('#edp-wp-result'),active=box.querySelector('#edp-wp-active');
 async function run(action){
   if(busy)return;
   if(action==='activate_waha'&&!confirm('Ativar WAHA para o WhatsApp do sistema? O recebimento Evolution será desativado enquanto WAHA estiver selecionada.'))return;
   if(action==='activate_evolution'&&!confirm('Voltar para Evolution? A configuração WAHA será preservada.'))return;
   if(action==='register'&&!confirm('Registrar o webhook nesta sessão WAHA? A API pode reiniciar a sessão.'))return;
   busy=true;box.querySelectorAll('button').forEach(b=>b.disabled=true);output.textContent='Consultando...';
   try{
     const d=await invoke(action,action==='save'?{url:url.value,session:session.value,key:key.value,site:location.origin}:null);
     active.textContent='API ativa: '+(d.provider==='waha'?'WAHA':'Evolution');
     if(action==='read'||action==='save'){url.value=d.url||'';session.value=d.session||'default';}
     key.value='';key.placeholder=d.key_saved?'Chave salva • deixe em branco para manter':'Digite a chave WAHA';
     const lines=['Configuração WAHA: '+(d.key_saved?'salva':'não configurada')];
     if(d.waha)lines.push('Sessão: '+d.waha.status+' | HTTP '+d.waha.http,'Webhook: '+(d.waha.registered?'registrado':'não confirmado'),d.waha.detail);
     output.textContent=lines.join('\n');
   }catch(e){output.textContent=String(e.message||e);}
   finally{busy=false;box.querySelectorAll('button').forEach(b=>b.disabled=false);}
 }
 box.addEventListener('click',e=>{const b=e.target.closest('button[data-act]');if(b)run(b.dataset.act);});
 run('read');
}
setInterval(render,1200);if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',render);else render();
})();
