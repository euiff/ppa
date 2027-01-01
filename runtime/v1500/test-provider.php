<?php
declare(strict_types=1);
require 'pkg/api/whatsapp_provider_v1500.php';
function eq($got,$want,string $label):void {if($got!==$want){fwrite(STDERR,"FAIL $label\n");exit(1);}echo "PASS $label\n";}
eq(v1500_url('https://example.com/'),'https://example.com','HTTPS endpoint');
eq(v1500_url('http://example.com'),'','reject plaintext');
eq(v1500_url('https://localhost'),'','reject local hostname');
eq(v1500_chat_id('(64) 99999-1234'),'5564999991234@c.us','Brazilian mobile');
eq(v1500_chat_id('5564999991234@s.whatsapp.net'),'5564999991234@c.us','convert Evolution JID');
eq(v1500_chat_id('123456789012345@lid'),'123456789012345@lid','preserve LID');
eq(v1500_chat_id('123456789-123456@g.us'),'123456789-123456@g.us','preserve group');
eq(v1500_chat_id('status@broadcast'),'','reject broadcast destination');
$event=['event'=>'message','session'=>'escalas','payload'=>['id'=>'false_5564999991234@c.us_ABCD','fromMe'=>false,'from'=>'5564999991234@c.us','body'=>'MENU','timestamp'=>123456]];
$r=v1500_normalize($event,'escalas');eq($r['data']['message']['conversation'],'MENU','MENU normalized');eq($r['data']['key']['remoteJid'],'5564999991234@c.us','real sender retained');eq($r['data']['key']['fromMe'],false,'received flag');
eq(v1500_normalize($event,'other'),null,'reject other session');
foreach(['1','2','3','4','5','não posso','25/01/2027'] as $text){$e=$event;$e['payload']['body']=$text;eq(v1500_normalize($e,'escalas')['data']['message']['conversation'],$text,'preserve menu command '.$text);}
$lid=$event;$lid['payload']['from']='123456789012345@lid';$n=v1500_normalize($lid,'escalas','5564999991234@c.us');eq($n['data']['key']['remoteJidAlt'],'5564999991234@c.us','LID identity mapping');
$own=$event;$own['payload']['fromMe']=true;eq(v1500_normalize($own,'escalas'),null,'ignore own outgoing message');
$group=$event;$group['payload']['from']='123456789-123456@g.us';eq(v1500_normalize($group,'escalas'),null,'ignore group inbound');
$other=$event;$other['event']='message.ack';eq(v1500_normalize($other,'escalas'),null,'ignore acknowledgments');
eq(v1500_normalize($event,'escalas')['data']['key']['id'],v1500_normalize($event,'escalas')['data']['key']['id'],'idempotent receipt key');
echo "All provider contract tests passed\n";
