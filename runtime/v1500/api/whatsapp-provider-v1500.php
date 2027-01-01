<?php
declare(strict_types=1);
require __DIR__.'/bootstrap.php';
$actor=require_auth();$ctx=user_context();
if(strtolower((string)($ctx['role']??''))!=='master')out(['data'=>null,'error'=>['message'=>'Acesso exclusivo do MASTER']],403);
if(($_SERVER['REQUEST_METHOD']??'')!=='POST')out(['data'=>null,'error'=>['message'=>'Use POST']],405);
header('Cache-Control: no-store');
require_once __DIR__.'/whatsapp_provider_v1500.php';
try {
  v1500_schema();$c=v1500_config();$in=input_json();$action=(string)($in['action']??'read');
  if($action==='save'){
    if(v1500_active())out(['data'=>null,'error'=>['message'=>'Selecione Evolution antes de editar a configuração WAHA ativa.']],409);
    $url=v1500_url((string)($in['url']??''));$session=trim((string)($in['session']??''));$site=v1500_url((string)($in['site']??''));
    $siteHost=parse_url($site,PHP_URL_HOST);$requestHost=preg_replace('/:\d+$/','',(string)($_SERVER['HTTP_HOST']??''));
    $key=trim((string)($in['key']??''));if($key==='')$key=(string)$c['waha_key'];
    if(!$url||!preg_match('/^[a-zA-Z0-9_-]{1,100}$/D',$session)||!$site||!is_string($siteHost)||strcasecmp($siteHost,$requestHost)!==0||strlen($key)<8||strlen($key)>512||preg_match('/[\r\n]/',$key))
      out(['data'=>null,'error'=>['message'=>'Confira a URL HTTPS, sessão e chave WAHA.']],400);
    $secret=(string)$c['hook_secret'];if($secret==='')$secret=bin2hex(random_bytes(32));
    db()->prepare('UPDATE whatsapp_provider_v1500 SET waha_url=?,waha_session=?,waha_key=?,site_url=?,hook_secret=?,hook_registered=0,updated_at=NOW() WHERE id=1')->execute([$url,$session,$key,$site,$secret]);
    $c=v1500_config();
  }elseif($action==='register'){
    $r=v1500_register($c);
    if(!$r['ok'])out(['data'=>null,'error'=>['message'=>'Falha ao registrar webhook WAHA (HTTP '.(int)$r['status'].').']],502);
    db()->exec('UPDATE whatsapp_provider_v1500 SET hook_registered=1,updated_at=NOW() WHERE id=1');
    $c=v1500_config();
  }elseif($action==='activate_waha'){
    $s=v1500_status($c);
    if(!$s['ok']||!$s['registered'])out(['data'=>null,'error'=>['message'=>'WAHA precisa estar WORKING e com webhook registrado. Conecte o QR, registre e confira o status.']],409);
    db()->exec("UPDATE whatsapp_provider_v1500 SET provider='waha',updated_at=NOW() WHERE id=1");
    $c=v1500_config();
  }elseif($action==='activate_evolution'){
    db()->exec("UPDATE whatsapp_provider_v1500 SET provider='evolution',updated_at=NOW() WHERE id=1");
    $c=v1500_config();
  }elseif(!in_array($action,['read','status'],true))out(['data'=>null,'error'=>['message'=>'Ação inválida']],400);
  if(in_array($action,['save','register','activate_waha','activate_evolution'],true)){
    try{audit($actor['id']??null,'whatsapp_provider_'.$action,'whatsapp_provider',['provider'=>$c['provider']],'info');}catch(Throwable $ignored){}
  }
  $data=['provider'=>$c['provider'],'url'=>$c['waha_url'],'session'=>$c['waha_session'],'key_saved'=>!empty($c['waha_key']),'hook_saved'=>!empty($c['hook_registered'])];
  if(in_array($action,['status','activate_waha','register'],true))$data['waha']=v1500_status($c);
  out(['data'=>$data,'error'=>null]);
}catch(Throwable $e){error_log('WAHA provider v1500: '.get_class($e));out(['data'=>null,'error'=>['message'=>'Não foi possível processar a configuração de WhatsApp. Consulte os logs.']],500);}
