<?php
declare(strict_types=1);
/** Escala de Proposito 1.4.99 - MASTER-only diagnostics for WhatsApp/Evolution. */
require __DIR__.'/bootstrap.php';
$actor=require_auth();
$ctx=user_context();
if(strtolower((string)($ctx['role']??''))!=='master'){
    out(['data'=>null,'error'=>['message'=>'Acesso exclusivo do MASTER']],403);
}
if(($_SERVER['REQUEST_METHOD']??'GET')!=='POST'){
    out(['data'=>null,'error'=>['message'=>'Use POST']],405);
}
require_once __DIR__.'/whatsapp_transport_v1424.php';

function diag1499_safe_status(string $base,string $instance,string $apiKey):array {
    if($base===''||$instance===''||$apiKey===''){
        return ['ok'=>false,'configured'=>false,'detail'=>'Configure URL, instância e chave da Evolution no painel global.'];
    }
    if(!preg_match('~^https://[A-Za-z0-9.-]+(?::\d+)?(?:/[\w./-]*)?$~D',$base)){
        return ['ok'=>false,'configured'=>true,'detail'=>'URL da Evolution inválida. É necessário HTTPS.'];
    }
    if(!function_exists('curl_init'))return ['ok'=>false,'configured'=>true,'detail'=>'Extensão cURL não disponível no PHP.'];
    $url=rtrim($base,'/').'/instance/connectionState/'.rawurlencode($instance);
    $ch=curl_init($url);
    curl_setopt_array($ch,[
        CURLOPT_RETURNTRANSFER=>true,CURLOPT_FOLLOWLOCATION=>false,
        CURLOPT_CONNECTTIMEOUT=>4,CURLOPT_TIMEOUT=>9,
        CURLOPT_HTTPHEADER=>['Accept: application/json','apikey: '.$apiKey],
        CURLOPT_SSL_VERIFYPEER=>true,CURLOPT_SSL_VERIFYHOST=>2,
        CURLOPT_NOSIGNAL=>1
    ]);
    $started=microtime(true);
    $body=curl_exec($ch);
    $code=(int)curl_getinfo($ch,CURLINFO_HTTP_CODE);
    $err=(string)curl_error($ch);
    curl_close($ch);
    $json=json_decode((string)$body,true);
    $state='';
    if(is_array($json)){
        $state=(string)($json['instance']['state']??$json['state']??$json['status']??'');
    }
    $state=strtolower(trim($state));
    $connected=in_array($state,['open','connected'],true);
    $detail=$connected?'Instância WhatsApp conectada':
        ($state!==''?'Instância: '.substr(preg_replace('/[^a-z0-9_-]/','',$state),0,30):
        ($code===401||$code===403?'Chave de autenticação recusada pela Evolution':
        ($code===404?'Endpoint/instância não encontrado ou API incompatível':
        ($code===0?'Sem resposta da Evolution: '.(stripos($err,'timed out')!==false?'tempo esgotado':'erro de rede'):
        'Estado da instância não reconhecido'))));
    return [
        'configured'=>true,'ok'=>$connected,'status_http'=>$code,
        'state'=>$state!==''?substr($state,0,30):'unknown',
        'duration_ms'=>(int)round((microtime(true)-$started)*1000),
        'detail'=>$detail
    ];
}
function diag1499_log_age(string $filename):array {
    $file=__DIR__.'/../storage/'.$filename;
    if(!is_file($file))return ['exists'=>false];
    return ['exists'=>true,'last_activity_at'=>date(DATE_ATOM,(int)filemtime($file)),
            'age_seconds'=>max(0,time()-(int)filemtime($file))];
}
function diag1499_cron_last():?string {
    try {
        $q=db()->prepare("SELECT valor FROM api_config WHERE chave='automation_last_run' AND igreja_id IS NULL ORDER BY updated_at DESC LIMIT 1");
        $q->execute([]);
        return ($v=$q->fetchColumn())?(string)$v:null;
    } catch(Throwable $ignored){return null;}
}
$input=input_json();
$action=(string)($input['action']??'diagnose');
if(!in_array($action,['diagnose','repair_webhook'],true)){
    out(['data'=>null,'error'=>['message'=>'Ação inválida']],400);
}
$base=rtrim(trim((string)config_value('evolution_url',null,'')),'/');
$key=trim((string)config_value('evolution_api_key',null,''));
$instance=trim((string)config_value('evolution_instance',null,''));
$status=diag1499_safe_status($base,$instance,$key);
$webhook=null;
if($action==='repair_webhook'){
    try{
        require_once __DIR__.'/automation_v130.php';
        $webhook=v1311_sync_evolution_webhook(true);
        $webhook=[
            'ok'=>!empty($webhook['ok']),
            'http_status'=>(int)($webhook['status']??0),
            'reason'=>(string)($webhook['reason']??'unknown')
        ];
        try{audit($actor['id']??null,'whatsapp_webhook_repair','api_config',['ok'=>$webhook['ok']],'info');}catch(Throwable $ignored){}
    }catch(Throwable $e){
        $webhook=['ok'=>false,'reason'=>'Não foi possível registrar o webhook. Verifique os logs do cPanel.'];
        error_log('[WhatsApp diagnose v1499] repair failed: '.get_class($e));
    }
}
out(['data'=>[
    'version'=>'1.4.99','check_at'=>date(DATE_ATOM),
    'evolution'=>$status,
    'webhook_repair'=>$webhook,
    'inbound'=>diag1499_log_age('whatsapp-webhook-entry-v1311.log'),
    'router'=>diag1499_log_age('whatsapp-pending-menu-v1311.log'),
    'sync'=>diag1499_log_age('whatsapp-webhook-sync-v1311.log'),
    'cron_last_run'=>diag1499_cron_last(),
    'next_steps'=>!empty($status['ok'])?
        'Instância conectada. Verifique entrada de mensagens no webhook e fila de respostas.':
        'Instância não confirmada como conectada. Corrija credenciais/conexão no Evolution Manager e teste novamente.'
],'error'=>null]);
