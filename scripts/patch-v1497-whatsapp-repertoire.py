#!/usr/bin/env python3
"""Escala de Propósito v1.4.97 — mensagem WhatsApp e página compartilhável do repertório."""
from pathlib import Path
import re,sys,datetime
root=Path(sys.argv[1])
dry=len(sys.argv)>2 and sys.argv[2]=='--check'
if (root/'VERSION').read_text().strip()!='1.4.96':raise SystemExit('Base diferente da 1.4.96')
api=root/'api'
notif=api/'whatsapp_scale_message_v1421.php'
menu=api/'volunteer_menu_v1435.php'
if not notif.is_file() or not menu.is_file():raise SystemExit('Arquivos de WhatsApp não encontrados')
a=notif.read_text()
b=menu.read_text()
if 'function v1421_build_scale_message' not in a or 'function v1436_repertoire_text' not in b:raise SystemExit('Âncoras incompatíveis: publicação interrompida')

# Remove somente a URL da confirmação individual; bot de respostas 1/2 permanece intacto.
p=re.compile(r'''(?m)^\s*if\(\$token\)\s*\{\s*\$base\s*=\s*['"]https://escaladeproposito\.com\.br['"];\s*\$m\s*\.=\s*".*?/confirmar/\{\$token\}";\s*\}\s*''',re.S)
a,num=p.subn('\n',a,count=1)
if num!=1:raise SystemExit('Formato da confirmação mudou, não publicar')
a=a.replace("    $token=function_exists('ensure_item_token')?ensure_item_token($itemId):null;\n","",1)
anchor='    $m.="\\n\\n*Confirme sua presença:*\\n*1* - ✅ Confirmar presença\\n*2* - ❌ Não posso participar";'
if a.count(anchor)!=1:raise SystemExit('Âncora das respostas 1/2 não encontrada')
a=a.replace(anchor,'''    // Os links externos do repertório ficam dentro de uma página única.
    if($songs) {
        require_once __DIR__.'/repertorio_publico_v1497.php';
        $rpUrl=rp1497_public_url($r);
        if($rpUrl!=='')$m.="\\n\\n🎶 *Repertório, letra, cifra e vídeo:*\\n{$rpUrl}";
    }
'''+anchor,1)
a=a.replace("'confirmation_link'=>true","'confirmation_link'=>false",1)
a=a.replace("'message_version'=>'1.4.21'","'message_version'=>'1.4.97'",1)

fn=re.compile(r'function v1436_repertoire_text\(array \$r\): string \{[\s\S]*?\n\}\n(?=function v1435_show_pdf_choices\()')
replacement=r'''function v1436_repertoire_text(array $r): string {
    $date=!empty($r['data'])?date('d/m/Y',strtotime((string)$r['data'])):'—';
    $time=substr(trim((string)($r['horario']??'')),0,5);
    $culto=trim((string)($r['culto_nome']??''))?:'Culto';
    $songs=[];
    try {$songs=function_exists('v1421_same_day_repertoire')?v1421_same_day_repertoire($r):[];}catch(Throwable $e){}
    $m="🎵 *Repertório do culto*\\n📋 {$culto}\\n📅 {$date}";
    if($time!=='')$m.="\\n🕒 {$time}";
    if(!$songs)return $m."\\n\\n_Ainda não há músicas no repertório._";
    $num=0;
    foreach($songs as $song) {
        $title=trim((string)($song['titulo']??''));
        if($title==='')continue;
        $num++;
        $m.="\\n\\n*{$num}. {$title}*";
        $artist=trim((string)($song['artista']??''));
        $key=trim((string)($song['tom']??''));
        if($artist!=='')$m.=" — {$artist}";
        if($key!=='')$m.=" (Tom: {$key})";
    }
    require_once __DIR__.'/repertorio_publico_v1497.php';
    $url=rp1497_public_url($r);
    if($url!=='')$m.="\\n\\n🔗 *Abrir letras, cifras e vídeos no Escala de Propósito:*\\n{$url}";
    $m.="\\n\\nDigite *MENU* para voltar.";
    return $m;
}
'''
b,n=fn.subn(lambda m:replacement,b,count=1)
if n!=1:raise SystemExit('Formato do menu repertório mudou, não publicar')
if dry:
    print('Compatibilidade do WhatsApp confirmada')
    sys.exit(0)
notif.write_text(a)
menu.write_text(b)

helper=r'''<?php
declare(strict_types=1);
function rp1497_schema():void {
 static $done=false;if($done)return;
 db()->exec("CREATE TABLE IF NOT EXISTS repertorio_links_publicos_v1497 (
 group_key CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL PRIMARY KEY,
 token CHAR(48) CHARACTER SET ascii COLLATE ascii_bin NOT NULL UNIQUE,
 igreja_id VARCHAR(100) NOT NULL, escala_id VARCHAR(100) NOT NULL,
 culto_id VARCHAR(100) NOT NULL DEFAULT '', data_culto DATE NOT NULL,
 criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
 ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci");
 $done=true;
}
function rp1497_public_url(array $r):string {
 try {
  $church=trim((string)($r['igreja_id']??''));
  $scale=trim((string)($r['escala_id']??''));
  $date=trim((string)($r['data']??''));
  $culto=trim((string)($r['culto_id']??''));
  if(!$church||!$scale||!preg_match('/^\d{4}-\d{2}-\d{2}$/D',$date))return '';
  rp1497_schema();
  $key=hash('sha256',json_encode([$church,$date,$culto!==''?$culto:'escala:'.$scale],JSON_UNESCAPED_UNICODE));
  $q=db()->prepare('SELECT token FROM repertorio_links_publicos_v1497 WHERE group_key=? LIMIT 1');
  $q->execute([$key]);$token=(string)($q->fetchColumn()?:'');
  if(!$token) {
   $candidate=bin2hex(random_bytes(24));
   $q=db()->prepare('INSERT IGNORE INTO repertorio_links_publicos_v1497 (group_key,token,igreja_id,escala_id,culto_id,data_culto) VALUES (?,?,?,?,?,?)');
   $q->execute([$key,$candidate,$church,$scale,$culto,$date]);
   $q=db()->prepare('SELECT token FROM repertorio_links_publicos_v1497 WHERE group_key=? LIMIT 1');
   $q->execute([$key]);$token=(string)($q->fetchColumn()?:'');
  }
  return preg_match('/^[a-f0-9]{48}$/D',$token)?'https://escaladeproposito.com.br/repertorio-publico.php?t='.$token:'';
 }catch(Throwable $e){error_log('Repertorio1497: '.get_class($e));return '';}
}
function rp1497_get(string $token):?array {
 if(!preg_match('/^[a-f0-9]{48}$/D',$token))return null;
 try {
  rp1497_schema();
  $q=db()->prepare('SELECT igreja_id,escala_id,culto_id,data_culto FROM repertorio_links_publicos_v1497 WHERE BINARY token=BINARY ? LIMIT 1');
  $q->execute([$token]);$row=$q->fetch(PDO::FETCH_ASSOC);return $row?:null;
 }catch(Throwable $e){return null;}
}
function rp1497_songs(array $link):array {
 if(!function_exists('v1421_same_day_repertoire'))return [];
 $context=['igreja_id'=>$link['igreja_id'],'escala_id'=>$link['escala_id'],
           'data'=>$link['data_culto'],'culto_id'=>$link['culto_id']];
 $songs=v1421_same_day_repertoire($context);
 $ids=[];
 foreach($songs as $s) {
  $id=trim((string)($s['musica_id']??''));
  if($id!==''&&!in_array($id,$ids,true))$ids[]=$id;
 }
 if(!$ids)return [];
 $ids=array_slice($ids,0,50);
 $holders=implode(',',array_fill(0,count($ids),'?'));
 $q=db()->prepare("SELECT id,titulo,artista,tom,link_youtube,link_spotify,link_cifra,letra,cifra FROM musicas WHERE BINARY igreja_id=BINARY ? AND id IN ($holders)");
 $q->execute(array_merge([$link['igreja_id']],$ids));
 $by=[];foreach($q->fetchAll(PDO::FETCH_ASSOC)?:[] as $r)$by[(string)$r['id']]=$r;
 $out=[];foreach($ids as $id)if(isset($by[$id]))$out[]=$by[$id];return $out;
}
function rp1497_event(array $link):array {
 $result=['church'=>'Igreja','service'=>'Culto','time'=>''];
 try {
  $q=db()->prepare('SELECT nome FROM igrejas WHERE BINARY id=BINARY ? LIMIT 1');
  $q->execute([$link['igreja_id']]);$result['church']=(string)($q->fetchColumn()?:'Igreja');
  if($link['culto_id']!=='') {
   $q=db()->prepare('SELECT nome,horario FROM cultos WHERE BINARY id=BINARY ? AND BINARY igreja_id=BINARY ? LIMIT 1');
   $q->execute([$link['culto_id'],$link['igreja_id']]);
   if($row=$q->fetch(PDO::FETCH_ASSOC)) {
    $result['service']=(string)$row['nome'];$result['time']=substr((string)($row['horario']??''),0,5);
   }
  }
 }catch(Throwable $e){}
 return $result;
}
''';
(api/'repertorio_publico_v1497.php').write_text(helper)
page=r'''<?php
declare(strict_types=1);
require_once __DIR__.'/api/bootstrap.php';
require_once __DIR__.'/api/repertorio_publico_v1497.php';
require_once __DIR__.'/api/whatsapp_scale_message_v1421.php';
header('Content-Type: text/html; charset=utf-8');
header('X-Robots-Tag: noindex,nofollow,noarchive');
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: no-referrer');
header('Cache-Control: private,no-store');
header("Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self' data:; frame-src https://www.youtube-nocookie.com; base-uri 'none'; form-action 'none'");
function esc($s):string{return htmlspecialchars((string)($s??''),ENT_QUOTES|ENT_SUBSTITUTE,'UTF-8');}
function txt($s):string{
 $v=(string)($s??'');
 $v=preg_replace('~<br\s*/?>~i,"\n",$v)??$v;
 $v=strip_tags($v);
 return trim(html_entity_decode($v,ENT_QUOTES|ENT_HTML5,'UTF-8'));
}
function urlAllowed($s,array $hosts):string {
 $u=trim((string)($s??''));if(!$u||!filter_var($u,FILTER_VALIDATE_URL))return '';
 $p=parse_url($u);if(!is_array($p)||strtolower((string)($p['scheme']??''))!=='https')return '';
 $host=strtolower((string)($p['host']??''));
 foreach($hosts as $ok)if($host===$ok||str_ends_with($host,'.'.$ok))return $u;
 return '';
}
function youtubeEmbed($src):string {
 $u=urlAllowed($src,['youtube.com','youtu.be']);if(!$u)return '';
 $p=parse_url($u);$host=strtolower((string)($p['host']??''));$id='';
 if($host==='youtu.be')$id=trim((string)($p['path']??''),'/');
 else {
  parse_str((string)($p['query']??''),$q);$id=(string)($q['v']??'');
  if(!$id){$parts=explode('/',trim((string)($p['path']??''),'/'));if(in_array($parts[0]??'',['shorts','embed','live'],true))$id=(string)($parts[1]??'');}
 }
 return preg_match('/^[A-Za-z0-9_-]{11}$/D',$id)?'https://www.youtube-nocookie.com/embed/'.$id:'';
}
$token=isset($_GET['t'])&&is_string($_GET['t'])?$_GET['t']:'';
$ctx=rp1497_get($token);
$error='';$songs=[];$event=['church'=>'','service'=>'','time'=>''];
if(!$ctx){http_response_code(404);$error='Este repertório não está disponível.';}
else{
 try{$songs=rp1497_songs($ctx);$event=rp1497_event($ctx);}
 catch(Throwable $e){http_response_code(503);$error='Não foi possível carregar o repertório agora.';}
}
$date=$ctx?date('d/m/Y',strtotime((string)$ctx['data_culto'])):'';
?>
<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex,nofollow">
<title>Repertório — Escala de Propósito</title>
<style>
*{box-sizing:border-box}body{margin:0;font:15px system-ui,-apple-system,Arial,sans-serif;color:#1d2433;background:linear-gradient(135deg,#eef0ff,#f8f9fe,#eaf7ff);min-height:100vh}
header{background:white;padding:17px 18px;border-bottom:1px solid #e4e8f6;font-weight:800}main{max-width:760px;margin:auto;padding:24px 15px 70px}
h1{font-size:clamp(25px,6vw,36px);margin:0 0 6px}.muted{color:#7b8497}.event,.song{background:white;border:1px solid #e5e8f5;border-radius:18px;box-shadow:0 8px 30px #26327312}
.event{padding:18px;margin:20px 0}.event strong{display:block}.event small{color:#7b8497}
.song{margin:12px 0;overflow:hidden}.song summary{display:flex;align-items:center;gap:11px;padding:15px;cursor:pointer;list-style:none}.song summary::-webkit-details-marker{display:none}
.note{width:43px;height:43px;display:grid;place-items:center;border-radius:13px;background:#ecebff;color:#4946ed;font-size:24px;flex-shrink:0}
.heading{flex:1;min-width:0}.heading strong,.heading small{display:block}.heading strong{font-size:16px}.heading small{color:#858fa1}.key{background:#eeedff;border-radius:8px;padding:5px;color:#4d48d8;font-size:12px;font-weight:700}
.detail{padding:0 15px 17px}.links{display:flex;gap:8px;flex-wrap:wrap;margin:9px 0}.links a{border-radius:8px;background:#f1f2f7;padding:8px 12px;text-decoration:none;color:#292d3b;font-weight:700;font-size:12px}
.tabs{display:flex;gap:5px;background:#f5f6fa;border-radius:12px;padding:5px;margin:14px 0}.tabs button{flex:1;border:0;padding:10px;background:transparent;color:#6d7488;font-weight:700;border-radius:9px;cursor:pointer}
.tabs button[aria-selected=true]{background:white;color:#4548ed;box-shadow:0 1px 8px #0001}
.panel{display:none}.panel.active{display:block}.panel pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;line-height:1.75;background:#f7f8fd;border-radius:12px;padding:14px;max-height:70vh;overflow:auto}
.empty{padding:15px;background:#f7f8fc;color:#7b8497;border-radius:10px}
.video{aspect-ratio:16/9}.video iframe{width:100%;height:100%;border:0;border-radius:12px}
</style></head><body><header>♫ Escala de Propósito</header><main>
<?php if($error): ?><h1>Repertório indisponível</h1><p><?=esc($error)?></p>
<?php else: ?>
<h1>🎵 Repertório do culto</h1><p class="muted">Músicas, tons, letras, cifras e vídeos do culto.</p>
<div class="event"><strong>⛪ <?=esc($event['church'])?></strong><strong><?=esc($event['service'])?></strong><small>📅 <?=esc($date)?> · <?=esc($event['time'])?> · <?=count($songs)?> música(s)</small></div>
<?php if(!$songs): ?><p class="empty">Ainda não há músicas publicadas neste repertório.</p><?php endif; ?>
<?php foreach($songs as $i=>$song):
$yt=urlAllowed($song['link_youtube']??'', ['youtube.com','youtu.be']);
$spotify=urlAllowed($song['link_spotify']??'', ['spotify.com']);
$cifra=urlAllowed($song['link_cifra']??'', ['cifraclub.com.br']);
$video=youtubeEmbed($yt);
$letra=txt($song['letra']??'');$acordes=txt($song['cifra']??'');
?><details class="song" <?=$i===0?'open':''?>><summary><span class="note">♫</span><span class="heading"><strong><?=($i+1)?>. <?=esc($song['titulo'])?></strong><small><?=esc($song['artista']??'')?></small></span><span class="key">Tom: <?=esc($song['tom']??'—')?></span></summary>
<div class="detail"><div class="links"><?php if($yt):?><a href="<?=esc($yt)?>" target="_blank" rel="noopener noreferrer">YouTube</a><?php endif;?><?php if($spotify):?><a href="<?=esc($spotify)?>" target="_blank" rel="noopener noreferrer">Spotify</a><?php endif;?><?php if($cifra):?><a href="<?=esc($cifra)?>" target="_blank" rel="noopener noreferrer">Cifra Club</a><?php endif;?></div>
<div class="tabs"><button aria-selected="true" data-tab="letra">Letra</button><button aria-selected="false" data-tab="cifra">Cifra</button><button aria-selected="false" data-tab="video">Vídeo</button></div>
<div class="panel active" data-panel="letra"><?php if($letra):?><pre><?=esc($letra)?></pre><?php else:?><p class="empty">Letra ainda não cadastrada.</p><?php endif;?></div>
<div class="panel" data-panel="cifra"><?php if($acordes):?><pre><?=esc($acordes)?></pre><?php else:?><p class="empty">Cifra ainda não cadastrada.</p><?php endif;?></div>
<div class="panel" data-panel="video"><?php if($video):?><div class="video"><iframe title="Vídeo" data-src="<?=esc($video)?>" loading="lazy" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div><?php else:?><p class="empty">Vídeo ainda não cadastrado.</p><?php endif;?></div></div></details>
<?php endforeach; ?>
<?php endif; ?></main><script>
document.querySelectorAll('.song').forEach(function(s){
 s.querySelectorAll('[data-tab]').forEach(function(b){
  b.addEventListener('click',function(){
   var tab=b.getAttribute('data-tab');
   s.querySelectorAll('[data-tab]').forEach(function(x){x.setAttribute('aria-selected',String(x===b));});
   s.querySelectorAll('[data-panel]').forEach(function(x){x.classList.toggle('active',x.getAttribute('data-panel')===tab);});
   if(tab==='video'){var f=s.querySelector('iframe[data-src]');if(f&&!f.src)f.src=f.dataset.src;}
  });
 });
});
</script></body></html>
''';
(root/'repertorio-publico.php').write_text(page)
(root/'VERSION').write_text('1.4.97\n')
sw=root/'sw.js'
if sw.exists():
 s=sw.read_text();s=re.sub(r'^/\* escala-version:[^*]+\*/\n?','',s,count=1)
 sw.write_text('/* escala-version:1.4.97 */\n'+s)
html=root/'sistema.html'
if html.exists():
 text=html.read_text()
 text,num=re.subn(r'(<script[^>]+src="/assets/index-[^"?]+\.js)(?:\?[^"]*)?(")',lambda m:m.group(1)+'?v=1.4.97'+m.group(2),text,count=1)
 if num!=1:raise SystemExit('HTML bundle incompatível')
 html.write_text(text)
print('v1.4.97 aplicada no pacote')
