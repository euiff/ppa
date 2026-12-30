/* Escala de Proposito v1.4.99 — diagnostico MASTER do WhatsApp, sem chaves expostas. */
(function(){
  'use strict';
  var id='edp-whatsapp-diagnose-v1499';
  var requestBusy=false;
  function allowedPage(){
    return /\/(logs-sistema|configuracoes)\/?$/.test(location.pathname);
  }
  function isMaster(){
    var body=document.body;
    if(!body)return false;
    var text=body.innerText||'';
    return /\bMASTER\b/.test(text) && /(?:Logs e erros|Config\. Global|Atualizações|Grupos WhatsApp)/i.test(text);
  }
  function ui(){
    var existing=document.getElementById(id);
    if(!allowedPage()||!isMaster()){
      if(existing)existing.remove();
      return;
    }
    if(existing)return;
    var wrap=document.createElement('aside');
    wrap.id=id;
    wrap.style.cssText='position:fixed;bottom:90px;right:15px;z-index:9000;width:min(390px,calc(100vw - 30px));background:#fff;border:1px solid #bfc9e7;border-radius:15px;box-shadow:0 12px 36px #1a2b4c33;padding:12px;font:14px system-ui,sans-serif;color:#182239';
    wrap.innerHTML='<details id="edp-diagnostics-drawer"><summary style="cursor:pointer;font-weight:bold;color:#273bd1">📲 Diagnóstico WhatsApp / Evolution</summary>'+
      '<p style="font-size:12px;line-height:1.5">Consulta a instância usando as credenciais já cadastradas no servidor, sem mostrá-las aqui.</p>'+
      '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:8px">'+
      '<button type="button" id="edp-dg-check" style="border:0;background:#4646eb;color:white;border-radius:8px;padding:9px 12px;cursor:pointer">Diagnosticar agora</button>'+
      '<button type="button" id="edp-dg-repair" style="border:1px solid #b5bfda;background:#f5f6ff;border-radius:8px;padding:9px 12px;cursor:pointer">Reparar webhook</button></div>'+
      '<pre id="edp-dg-result" style="white-space:pre-wrap;overflow-wrap:anywhere;background:#f1f4fa;border-radius:8px;padding:8px;font:12px system-ui;max-height:240px;overflow:auto" role="status" aria-live="polite">Clique em Diagnosticar agora.</pre>'+
      '</details>';
    document.body.appendChild(wrap);
    var check=document.getElementById('edp-dg-check');
    var repair=document.getElementById('edp-dg-repair');
    var output=document.getElementById('edp-dg-result');
    function print(result){
      var d=result&&result.data||{};
      var v=d.evolution||{};
      var lines=[
        'Evolution: '+(v.ok?'CONECTADA':'NÃO CONFIRMADA'),
        'Estado: '+(v.state||'desconhecido'),
        'HTTP: '+(v.status_http===undefined?'—':v.status_http)+' • '+(v.duration_ms||'—')+' ms',
        (v.detail||''),
        'Webhook entrada: '+(d.inbound&&d.inbound.last_activity_at||'sem registro'),
        'MENU / respostas: '+(d.router&&d.router.last_activity_at||'sem registro'),
        'Sincronização webhook: '+(d.sync&&d.sync.last_activity_at||'sem registro'),
        'Último CRON: '+(d.cron_last_run||'não informado')
      ];
      if(d.webhook_repair)lines.push('Reparo webhook: '+(d.webhook_repair.ok?'CONCLUÍDO':'FALHOU')+
      ' / '+(d.webhook_repair.reason||''));
      lines.push('Observação: domínio online não prova WhatsApp conectado.');
      output.textContent=lines.join('\n');
    }
    async function execute(action){
      if(requestBusy)return;
      if(action==='repair_webhook'){
        var yes=confirm('Registrar novamente o webhook da Evolution para o Escala de Propósito? Isso não reconecta a sessão WhatsApp nem altera os outros grupos.');
        if(!yes)return;
      }
      requestBusy=true;check.disabled=true;repair.disabled=true;
      output.textContent='Consultando o servidor...';
      try{
        var token=localStorage.getItem('escala-facil.auth-token')||'';
        var res=await fetch('/api/whatsapp-diagnose-v1499.php',{
          method:'POST',credentials:'same-origin',cache:'no-store',
          headers:{'Content-Type':'application/json','Accept':'application/json','Authorization':'Bearer '+token},
          body:JSON.stringify({action:action})
        });
        var body=await res.json();
        if(!res.ok||body.error)throw new Error(body.error&&body.error.message||'HTTP '+res.status);
        print(body);
      }catch(err){output.textContent='Falha ao consultar: '+String(err.message||err);}
      finally{requestBusy=false;check.disabled=false;repair.disabled=false;}
    }
    check.onclick=function(){execute('diagnose')};
    repair.onclick=function(){execute('repair_webhook')};
  }
  var last='';
  setInterval(function(){
    if(location.pathname!==last || !document.getElementById(id)){
      last=location.pathname;ui();
    }
  },1500);
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',ui);
  else ui();
})();
