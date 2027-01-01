<?php
declare(strict_types=1);
require_once __DIR__.'/bootstrap.php';
require_once __DIR__.'/whatsapp_provider_v1500.php';
function v1500_webhook_out(int $status,string $reason):never{
 http_response_code($status);header('Content-Type: application/json');echo json_encode(['ok'=>$status<400,'reason'=>$reason]);exit;
}
if(($_SERVER['REQUEST_METHOD']??'')!=='POST')v1500_webhook_out(405,'method');
$c=v1500_config();$secret=(string)($c['hook_secret']??'');$offered=(string)($_SERVER['HTTP_X_ESCALA_WAHA_TOKEN']??'');
if($secret===''||$offered===''||!hash_equals($secret,$offered))v1500_webhook_out(401,'unauthorized');
if(($c['provider']??'')!=='waha')v1500_webhook_out(200,'inactive_provider');
$raw=file_get_contents('php://input',false,null,0,1048577);
if(!is_string($raw)||strlen($raw)>1048576)v1500_webhook_out(413,'payload_too_large');
$event=json_decode($raw,true);if(!is_array($event))v1500_webhook_out(400,'invalid_json');
$body=v1500_normalize($event,(string)$c['waha_session']);if(!$body)v1500_webhook_out(200,'ignored');
$from=$body['data']['key']['remoteJid'];
if(str_ends_with($from,'@lid')){
 $r=v1500_request($c,'GET','/api/'.rawurlencode($c['waha_session']).'/lids/'.rawurlencode($from),null,true);
 $phone=$r['body']['pn']??null;
 if(is_string($phone)&&preg_match('/^[0-9]{8,15}@c\.us$/D',$phone)){
   $body=v1500_normalize($event,(string)$c['waha_session'],$phone);
   $GLOBALS['ESCALA_WAHA_REPLY_MAP'][v1500_chat_id($phone)]=$from;
 }
}
try{
 $q=db()->prepare('INSERT IGNORE INTO whatsapp_waha_receipts_v1500(message_key) VALUES(?)');$q->execute([$body['data']['key']['id']]);
 if($q->rowCount()===0)v1500_webhook_out(200,'duplicate');
 if(random_int(1,100)===1)db()->exec("DELETE FROM whatsapp_waha_receipts_v1500 WHERE received_at<DATE_SUB(NOW(),INTERVAL 7 DAY)");
}catch(Throwable $e){v1500_webhook_out(503,'receipt_unavailable');}
$GLOBALS['ESCALA_WAHA_AUTHENTICATED']=true;
$GLOBALS['ESCALA_WAHA_BODY']=$body;
require __DIR__.'/webhook-entry-v1311.php';
