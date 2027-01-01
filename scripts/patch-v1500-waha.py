from pathlib import Path
import re, shutil, sys
root=Path(sys.argv[1]); api=root/'api'
assert (root/'VERSION').read_text().strip()=='1.4.99'
src=Path('runtime/v1500')
for rel in ['api/whatsapp_provider_v1500.php','api/whatsapp-provider-v1500.php','api/webhook-waha-v1500.php','master-whatsapp-provider-v1500.js']:
    shutil.copyfile(src/rel,root/rel)
def edit(path, pairs):
    p=root/path;s=p.read_text(encoding='utf-8')
    for old,new in pairs:
        if s.count(old)!=1:raise RuntimeError(f'{path}: expected exactly one {old[:90]!r}, got {s.count(old)}')
        s=s.replace(old,new,1)
    p.write_text(s,encoding='utf-8')
edit('api/whatsapp_transport_v1424.php',[
 ("require_once __DIR__.'/plan_features_v1465.php';","require_once __DIR__.'/plan_features_v1465.php';\nrequire_once __DIR__.'/whatsapp_provider_v1500.php';"),
 ("function v1424_evolution_send(string $number,string $text,?string $igrejaId=null,bool $interactive=false): array {",
  "function v1424_evolution_send(string $number,string $text,?string $igrejaId=null,bool $interactive=false): array {\n    if(v1500_active())return v1500_send($number,$text,$igrejaId,$interactive);"),
 ("$meta['transport_version']='1.4.98';","$meta['transport_version']='1.5.00';$meta['provider']=$res['provider']??'evolution';"),
 ("log_whatsapp($tipo,v1424_phone($phone),$message,$res,$igrejaId,$meta);",
  "log_whatsapp($tipo,v1500_active()?(v1500_chat_id($phone)?:v1424_phone($phone)):v1424_phone($phone),$message,$res,$igrejaId,$meta);")
])
edit('api/webhook-entry-v1311.php',[
 ("$body=json_decode($raw,true);",
  "$body=$GLOBALS['ESCALA_WAHA_BODY']??json_decode($raw,true);\nif(isset($GLOBALS['ESCALA_WAHA_BODY']))$raw=json_encode($body,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES);"),
 ("if(defined('ESCALAS_TOP_V1311_UNIT_TEST'))return;",
  "if(defined('ESCALAS_TOP_V1311_UNIT_TEST'))return;\nrequire_once __DIR__.'/bootstrap.php';\nrequire_once __DIR__.'/whatsapp_provider_v1500.php';\nif(v1500_active()&&empty($GLOBALS['ESCALA_WAHA_AUTHENTICATED']))v1311e_out(['ok'=>true,'reason'=>'inactive_evolution']);"),
 ("    if(!empty($GLOBALS['ESCALAS_TOP_V1311_ALLOW_LEGACY'])){",
  "    if(!empty($GLOBALS['ESCALA_WAHA_AUTHENTICATED']))v1311e_out(['ok'=>true,'reason'=>'waha_router_complete']);\n    if(!empty($GLOBALS['ESCALAS_TOP_V1311_ALLOW_LEGACY'])){")
])
edit('api/confirmation_router_v1311.php',[
 ("function v1311_webhook_authorization(array $body): array {",
  "function v1311_webhook_authorization(array $body): array {\n    if(!empty($GLOBALS['ESCALA_WAHA_AUTHENTICATED']))return ['ok'=>true,'source'=>'waha_header'];\n    if(function_exists('v1500_active')&&v1500_active())return ['ok'=>false,'source'=>'inactive_evolution'];")
])
edit('api/webhook_sync_v1311.php',[
 ("function v1311_sync_evolution_webhook(bool $force=false):array{",
  "function v1311_sync_evolution_webhook(bool $force=false):array{\n    require_once __DIR__.'/whatsapp_provider_v1500.php';\n    if(v1500_active())return ['ok'=>true,'changed'=>false,'configured'=>true,'reason'=>'waha_selected_manual_webhook'];")
])
edit('api/volunteer_menu_v1435.php',[
 ("    try{$base=rtrim(v1424_cfg('evolution_url',$ig),'/');",
  """    if(v1500_active()){
        $res=v1500_send_pdf($sender,$caption,$url,'escala-completa-'.$date.'.pdf',$ig,true);
        try{if(function_exists('log_whatsapp'))log_whatsapp('whatsapp_pdf',$sender,$caption,$res,$ig,['scale_id'=>$r['escala_id'],'provider'=>'waha']);}catch(Throwable $e){}
        if(!empty($res['ok']))return true;
        // Do not send duplicate fallback after an ambiguous timeout.
        if(!empty($res['transient']))return false;
        return v1311p_send($sender,$ig,"📄 *PDF da escala completa*\\n\\n".$url,'pdf_link_fallback',['escala_id'=>$r['escala_id']]);
    }
    try{$base=rtrim(v1424_cfg('evolution_url',$ig),'/');""")
])
for ver in ['1472','1473']:
    f='api/whatsapp_group_reminder_v'+ver+'.php'
    edit(f,[
      (f"function v{ver}_list_groups(string $igrejaId): array {{",
       f"function v{ver}_list_groups(string $igrejaId): array {{\n    if(v1500_active())return v1500_groups($igrejaId);"),
      (f"function v{ver}_group_send(string $igrejaId,string $groupJid,string $message,string $pdfUrl,string $fileName,array $meta=[]): array {{",
       f"""function v{ver}_group_send(string $igrejaId,string $groupJid,string $message,string $pdfUrl,string $fileName,array $meta=[]): array {{
    if(v1500_active()){{
        if(!preg_match('/^[0-9-]+@g\\.us$/D',$groupJid))return v1500_error('Grupo inválido',400,true);
        $res=$pdfUrl!==''?v1500_send_pdf($groupJid,$message,$pdfUrl,$fileName,$igrejaId):v1500_send($groupJid,$message,$igrejaId);
        if(empty($res['ok'])&&empty($res['transient'])&&$pdfUrl!==''&&in_array((int)($res['status']??0),[400,404,415,422,501],true))$res=v1500_send($groupJid,$message."\\n\\n📄 PDF da escala: ".$pdfUrl,$igrejaId);
        try{{if(function_exists('log_whatsapp'))log_whatsapp('whatsapp_group_scale',$groupJid,$message,$res,$igrejaId,$meta+['provider'=>'waha']);}}catch(Throwable $e){{}}
        return $res;
    }}"""),
      (f"function v{ver}_test_group(string $igrejaId,string $groupJid): array {{",
       f"""function v{ver}_test_group(string $igrejaId,string $groupJid): array {{
    if(v1500_active()){{
        $jid=v1500_chat_id($groupJid);if(!str_ends_with($jid,'@g.us'))return v1500_error('Grupo inválido',400,true);
        return v1500_send($jid,"✅ Teste do Escala de Propósito\\n\\nGrupo configurado para receber lembretes das escalas.",$igrejaId);
    }}""")
    ])
edit('api/master-whatsapp-groups-v1475.php',[
 ("function mwg1475_list_groups(): array {","function mwg1475_list_groups(): array {\n    if(v1500_active())return v1500_groups();")
])
# Preserve Evolution diagnostics, add the independent provider panel.
p=root/'sistema.html';s=p.read_text(encoding='utf-8')
assert 'master-whatsapp-diagnose-v1499.js?v=1.4.99' in s
s=s.replace('</body>','<script defer src="/master-whatsapp-provider-v1500.js?v=1.5.00"></script>\n</body>',1)
assert 'master-whatsapp-provider-v1500.js?v=1.5.00' in s
s,n=re.subn(r'(<script[^>]+src="/assets/index-[^"?]+\.js)(?:\?[^"]*)?(")',lambda m:m[1]+'?v=1.5.00'+m[2],s,count=1);assert n==1
p.write_text(s,encoding='utf-8')
p=root/'sw.js';s=p.read_text(encoding='utf-8');s=re.sub(r'^/\* escala-version:[^*]+\*/\n?','',s,count=1);p.write_text('/* escala-version:1.5.00 */\n'+s,encoding='utf-8')
(root/'VERSION').write_text('1.5.00\n')
(root/'ATUALIZACAO-v1.5.00.md').write_text("""# Escala de Propósito v1.5.00 — WAHA e Evolution

- Evolution permanece ativa por padrão. O MASTER pode configurar WAHA com credenciais independentes, registrar webhook e ativar manualmente, retornando à Evolution sem perder sua configuração.
- O webhook WAHA autentica com segredo exclusivo e ignora notificações do provedor inativo, mensagens próprias e grupos. Normaliza mensagens privadas para os roteadores existentes.
- Transportes de texto, PDF e grupos têm integração WAHA, respeitando os recursos de plano por igreja.
- A sessão WAHA deverá estar WORKING. Escaneie QR no Dashboard antes de ativar. O registro pode reiniciar a sessão.
- Não há fallback automático entre provedores; isso evita envio duplicado. Validação real exige teste com uma conta WhatsApp conectada e acesso ao cPanel.
- Este pacote é uma atualização incremental de 1.4.99. Os dados do banco, arquivos de configuração e credenciais Evolution são preservados. Não substitui os arquivos privados básicos da instalação.
""",encoding='utf-8')
print('WAHA v1.5.00 patch applied')
