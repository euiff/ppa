<?php
declare(strict_types=1);
/** Global, opt-in WhatsApp transport. No provider credentials are returned to clients. */
function v1500_schema():void {
    db()->exec("CREATE TABLE IF NOT EXISTS whatsapp_provider_v1500 (
      id TINYINT NOT NULL PRIMARY KEY, provider VARCHAR(15) NOT NULL DEFAULT 'evolution',
      waha_url VARCHAR(255) NOT NULL DEFAULT '', waha_session VARCHAR(100) NOT NULL DEFAULT '',
      waha_key TEXT NULL, hook_secret CHAR(64) NOT NULL DEFAULT '', site_url VARCHAR(255) NOT NULL DEFAULT '',
      hook_registered TINYINT NOT NULL DEFAULT 0, updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
    db()->exec("INSERT IGNORE INTO whatsapp_provider_v1500(id) VALUES(1)");
    db()->exec("CREATE TABLE IF NOT EXISTS whatsapp_waha_receipts_v1500 (message_key CHAR(64) NOT NULL PRIMARY KEY, received_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, KEY idx_waha_received(received_at)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
}
function v1500_config():array {
    try{$q=db()->query("SELECT * FROM whatsapp_provider_v1500 WHERE id=1");$r=$q->fetch(PDO::FETCH_ASSOC);if(is_array($r))return $r;}catch(Throwable $e){}
    return ['provider'=>'evolution','waha_url'=>'','waha_session'=>'','waha_key'=>'','hook_secret'=>'','site_url'=>'','hook_registered'=>0];
}
function v1500_active():bool{return (v1500_config()['provider']??'')==='waha';}
function v1500_url(string $url):string {
    $url=rtrim(trim($url),'/');
    return preg_match('~^https://[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.[a-z]{2,63}(?::[0-9]{1,5})?$~iD',$url)?$url:'';
}
function v1500_chat_id(string $recipient):string {
    $r=trim($recipient);
    if(preg_match('/^[0-9]{5,30}@lid$/D',$r)||preg_match('/^[0-9-]{8,80}@g\.us$/D',$r))return $r;
    if(preg_match('/^([0-9]{8,15})@(c\.us|s\.whatsapp\.net)$/D',$r,$m))$d=$m[1];
    elseif(preg_match('/^[+0-9(). \-]+$/D',$r))$d=preg_replace('/\D/','',$r);
    else return '';
    if(strlen($d)===10||strlen($d)===11)$d='55'.$d;
    if(strlen($d)<10||strlen($d)>15)return '';
    $id=$d.'@c.us';
    return $GLOBALS['ESCALA_WAHA_REPLY_MAP'][$id]??$id;
}
function v1500_error(string $message,int $status=0,bool $nonRetryable=false):array {
    return ['ok'=>false,'status'=>$status,'error'=>$message,'provider'=>'waha','non_retryable'=>$nonRetryable];
}
function v1500_request(array $c,string $method,string $path,?array $payload=null,bool $interactive=false):array {
    $base=v1500_url((string)($c['waha_url']??''));$key=(string)($c['waha_key']??'');
    if($base===''||$key===''||preg_match('/[\r\n]/',$key))return v1500_error('WAHA não configurada.');
    if(!function_exists('curl_init'))return v1500_error('cURL indisponível.');
    $ch=curl_init($base.$path);
    $opts=[CURLOPT_RETURNTRANSFER=>true,CURLOPT_FOLLOWLOCATION=>false,CURLOPT_SSL_VERIFYPEER=>true,CURLOPT_SSL_VERIFYHOST=>2,
      CURLOPT_CUSTOMREQUEST=>$method,CURLOPT_CONNECTTIMEOUT=>$interactive?3:5,CURLOPT_TIMEOUT=>$interactive?7:20,CURLOPT_NOSIGNAL=>1,
      CURLOPT_HTTPHEADER=>['Accept: application/json','Content-Type: application/json','X-Api-Key: '.$key]];
    if(defined('CURLOPT_PROTOCOLS')&&defined('CURLPROTO_HTTPS'))$opts[CURLOPT_PROTOCOLS]=CURLPROTO_HTTPS;
    if($payload!==null)$opts[CURLOPT_POSTFIELDS]=json_encode($payload,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR);
    curl_setopt_array($ch,$opts);$t=microtime(true);$raw=curl_exec($ch);$status=(int)curl_getinfo($ch,CURLINFO_HTTP_CODE);$err=curl_errno($ch);curl_close($ch);
    $j=json_decode((string)$raw,true);
    $ok=$status>=200&&$status<300&&is_array($j)&&empty($j['error'])&&(!isset($j['statusCode'])||(int)$j['statusCode']<400);
    return ['ok'=>$ok,'status'=>$status,'body'=>is_array($j)?$j:null,'provider'=>'waha','duration_ms'=>(int)((microtime(true)-$t)*1000),
      'error'=>$ok?null:($err?'Falha de conexão/tempo limite na WAHA':'WAHA respondeu HTTP '.$status),'transient'=>$status===0||$status===408||$status===429||$status>=500];
}
function v1500_allowed(?string $igrejaId):bool {
    return !$igrejaId||!function_exists('v1465_feature_enabled')||v1465_feature_enabled($igrejaId,'whatsapp');
}
function v1500_send(string $recipient,string $text,?string $igrejaId=null,bool $interactive=false,?array $file=null,array $c=[]):array {
    if(!v1500_allowed($igrejaId))return v1500_error('WhatsApp não habilitado para esta igreja.',403,true);
    $c=$c?:v1500_config();$chat=v1500_chat_id($recipient);$session=(string)($c['waha_session']??'');
    if($chat===''||$session==='')return v1500_error('Destino ou sessão WAHA inválido.',400,true);
    if(trim($text)===''&&$file===null)return v1500_error('Mensagem vazia.',400,true);
    $p=['session'=>$session,'chatId'=>$chat];
    if($file!==null){$path='/api/sendFile';$p['caption']=$text;$p['file']=$file;}
    else {$path='/api/sendText';$p['text']=$text;}
    $r=v1500_request($c,'POST',$path,$p,$interactive);
    // WAHA success contains the message identifier; never treat an empty success as delivery.
    if($r['ok']&&empty($r['body']['id'])){$r['ok']=false;$r['error']='WAHA não retornou identificador da mensagem.';}
    // Return only delivery metadata, not raw provider data or configuration.
    $id=$r['body']['id']??null;$r['body']=['id'=>is_scalar($id)?(string)$id:null,'ack'=>$r['body']['ack']??null];
    return $r+['instance'=>$session,'number'=>$chat,'payload_mode'=>$file===null?'text':'document'];
}
function v1500_send_pdf(string $recipient,string $caption,string $url,string $filename,?string $igrejaId=null,bool $interactive=false):array {
    if(!preg_match('~^https://[^/]+/api/scale-day-pdf-v143[45]\.php\?t=[a-f0-9]+$~iD',$url))return v1500_error('Link do PDF inválido.',400,true);
    return v1500_send($recipient,$caption,$igrejaId,$interactive,['mimetype'=>'application/pdf','filename'=>$filename,'url'=>$url]);
}
function v1500_groups(?string $igrejaId=null):array {
    if(!v1500_allowed($igrejaId))return ['ok'=>false,'groups'=>[],'error'=>'WhatsApp desabilitado para esta igreja.'];
    $c=v1500_config();$s=(string)$c['waha_session'];if($s==='')return ['ok'=>false,'groups'=>[],'error'=>'Sessão WAHA não configurada.'];
    $r=v1500_request($c,'GET','/api/'.rawurlencode($s).'/groups');
    if(!$r['ok'])return ['ok'=>false,'groups'=>[],'status'=>$r['status'],'error'=>$r['error']];
    $groups=[];$walk=null;$walk=static function($node)use(&$walk,&$groups){
      if(!is_array($node))return;
      $id=$node['id']??null;if(is_array($id))$id=$id['_serialized']??null;
      if(is_string($id)&&preg_match('/^[0-9-]+@g\.us$/D',$id)){
        $name=$node['name']??$node['subject']??$id;$groups[$id]=['jid'=>$id,'name'=>is_string($name)?$name:$id,
          'participants'=>is_array($node['participants']??null)?count($node['participants']):null];return;
      }foreach($node as $v)if(is_array($v))$walk($v);
    };$walk($r['body']);$list=array_values($groups);usort($list,fn($a,$b)=>strnatcasecmp($a['name'],$b['name']));
    return ['ok'=>true,'groups'=>$list,'instance'=>$s,'count'=>count($list),'status'=>$r['status']];
}
function v1500_normalize(array $event,string $session,?string $phone=null):?array {
    if(($event['event']??'')!=='message'||($event['session']??'')!==$session)return null;
    $p=$event['payload']??null;
    if(!is_array($p)||($p['fromMe']??null)!==false||!is_string($p['id']??null)||$p['id']===''||!is_string($p['body']??null)||trim($p['body'])==='')return null;
    $from=$p['from']??null;if(!is_string($from)||!preg_match('/^[0-9]{5,30}@(c\.us|lid|s\.whatsapp\.net)$/D',$from))return null;
    $key=['remoteJid'=>$from,'fromMe'=>false,'id'=>substr(hash('sha256','waha|'.$session.'|'.$p['id']),0,64)];
    if($phone&&preg_match('/^[0-9]{8,15}@(c\.us|s\.whatsapp\.net)$/D',$phone))$key['remoteJidAlt']=$phone;
    return ['event'=>'messages.upsert','instance'=>$session,'data'=>['key'=>$key,'message'=>['conversation'=>$p['body']],'messageTimestamp'=>(int)($p['timestamp']??time())]];
}
function v1500_webhook_url(array $c):string{return v1500_url((string)$c['site_url']).'/api/webhook-waha-v1500.php';}
function v1500_session(array $c):array {
    if(!preg_match('/^[a-zA-Z0-9_-]{1,100}$/D',(string)($c['waha_session']??'')))return v1500_error('Sessão inválida',400);
    return v1500_request($c,'GET','/api/sessions/'.rawurlencode($c['waha_session']),null,true);
}
function v1500_status(array $c):array {
    $r=v1500_session($c);$b=$r['body']??[];$state=is_string($b['status']??null)?$b['status']:'UNKNOWN';
    $registered=false;
    foreach(($b['config']['webhooks']??[]) as $hook){
      if(($hook['url']??'')===v1500_webhook_url($c)&&in_array('message',$hook['events']??[],true)){
        foreach(($hook['customHeaders']??[]) as $h){
          if(strcasecmp((string)($h['name']??''),'X-Escala-Waha-Token')===0&&hash_equals((string)$c['hook_secret'],(string)($h['value']??'')))$registered=true;
        }
      }
    }
    return ['ok'=>$r['ok']&&$state==='WORKING','status'=>$state,'http'=>$r['status'],'registered'=>$registered,'detail'=>$r['ok']?'Sessão '.$state:($r['error']??'Falha na WAHA')];
}
function v1500_register(array $c):array {
    $r=v1500_session($c);if(!$r['ok'])return v1500_error('Não foi possível consultar sessão WAHA.',(int)$r['status']);
    $old=$r['body']['config']??null;if(!is_array($old)||v1500_url((string)$c['site_url'])===''||empty($c['hook_secret']))return v1500_error('Configuração do webhook incompleta.',400);
    $target=v1500_webhook_url($c);$hooks=[];
    foreach(($old['webhooks']??[]) as $h){if(($h['url']??'')!==$target)$hooks[]=$h;}
    $hooks[]=['url'=>$target,'events'=>['message'],'customHeaders'=>[['name'=>'X-Escala-Waha-Token','value'=>$c['hook_secret']]]];
    $old['webhooks']=$hooks;
    $r=v1500_request($c,'PUT','/api/sessions/'.rawurlencode($c['waha_session']),['name'=>$c['waha_session'],'config'=>$old]);
    return ['ok'=>$r['ok'],'status'=>$r['status'],'error'=>$r['error']];
}
