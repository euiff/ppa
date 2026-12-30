#!/usr/bin/env python3
"""v1.4.98 - Fast interactive WhatsApp replies (MENU 1-5 / confirmations).
Do not alter the normal background notification transport.
"""
from pathlib import Path
import sys,re
root=Path(sys.argv[1])
if (root/'VERSION').read_text().strip()!='1.4.97':
    raise SystemExit('Base 1.4.97 esperada. Abortando sem alteracao.')
p=root/'api'/'whatsapp_transport_v1424.php'
s=p.read_text(encoding='utf-8')
def once(old,new,label):
    global s
    n=s.count(old)
    if n!=1:raise RuntimeError(f'Anchor {label} expected once, found {n}')
    s=s.replace(old,new,1)
once('function v1424_http_json(string $url,array $payload,array $headers): array {',
     'function v1424_http_json(string $url,array $payload,array $headers,bool $interactive=false): array {',
     'HTTP signature')
once("    if(function_exists('http_json')) return http_json($url,'POST',$payload,$headers);",
"""    // API lenta nao deve bloquear respostas MENU/1/2. Envio interativo tem
    // limite baixo e nao tenta multiplos reenvios dentro do webhook.
    if(!$interactive && function_exists('http_json')) return http_json($url,'POST',$payload,$headers);
    if(!function_exists('curl_init')) return ['ok'=>false,'status'=>0,'error'=>'cURL indisponivel'];
    $timeout=$interactive?7:25;$connect=$interactive?3:10;
    $started=microtime(true);""",'http_json bypass')
once('CURLOPT_TIMEOUT=>25,CURLOPT_CONNECTTIMEOUT=>10',
     'CURLOPT_TIMEOUT=>$timeout,CURLOPT_CONNECTTIMEOUT=>$connect,CURLOPT_NOSIGNAL=>1',
     'Timeout policy')
once("return ['ok'=>$status>=200&&$status<300,'status'=>$status,'body'=>$json??$body,'raw'=>(string)$body,'error'=>$err?:null];",
"""return ['ok'=>$status>=200&&$status<300,'status'=>$status,'body'=>$json??$body,'raw'=>(string)$body,'error'=>$err?:null,'duration_ms'=>(int)round((microtime(true)-$started)*1000),'interactive'=>$interactive];""",
     'timing')
once('function v1424_evolution_send(string $number,string $text,?string $igrejaId=null): array {',
     'function v1424_evolution_send(string $number,string $text,?string $igrejaId=null,bool $interactive=false): array {',
     'Evolution signature')
once('$first=v1424_http_json($url,$payload,$headers);$first',
     '$first=v1424_http_json($url,$payload,$headers,$interactive);$first',
     'Evolution first call')
once('if($status===0||$status===408||$status===425||$status===429||$status>=500){\n        $firstStatus=',
     'if(!$interactive && ($status===0||$status===408||$status===425||$status===429||$status>=500)){\n        $firstStatus=',
     'Suppress retries inside webhook')
once("v1424_http_json($url,['number'=>$number,'textMessage'=>['text'=>$text]],$headers)",
     "v1424_http_json($url,['number'=>$number,'textMessage'=>['text'=>$text]],$headers,$interactive)",
     'Nested message fallback')

once('    $res=v1424_evolution_send($phone,$message,$igrejaId);',
"""    $interactive=in_array($tipo,[
        'whatsapp_pending_menu','whatsapp_confirmation_reply',
        'whatsapp_quiz_reply','whatsapp_confirmation_unresolved',
        'whatsapp_scale_response_leader','whatsapp_scale_refusal_reason_leader'
    ],true);
    $res=v1424_evolution_send($phone,$message,$igrejaId,$interactive);""",
    'Interactive classifications')
once("$meta['transport_version']='1.4.33';",
     "$meta['transport_version']='1.4.98';$meta['interactive_fast_path']=$interactive;"+
     "if(isset($res['duration_ms']))$meta['duration_ms']=(int)$res['duration_ms'];",
     'Metadata')
p.write_text(s,encoding='utf-8')

# Recovery from a timeout is performed by the existing retry CRON, rather than
# holding the webhook connection open with repeated HTTP retries.
p=root/'api'/'automation_v130.php'
s=p.read_text(encoding='utf-8')
needle="v1424_evolution_send((string)$r['destinatario'],(string)$r['mensagem'],($r['igreja_id']??null)?:null);"
if s.count(needle)!=1:
    raise RuntimeError('Expected one interactive recovery call')
s=s.replace(needle,"v1424_evolution_send((string)$r['destinatario'],(string)$r['mensagem'],($r['igreja_id']??null)?:null,true);",1)
p.write_text(s,encoding='utf-8')

# Version/caching update only: do not modify menus, rules, recipient selection,
# confirmations, or scheduling.
(root/'VERSION').write_text('1.4.98\n',encoding='utf-8')
p=root/'sw.js'
s=p.read_text(encoding='utf-8')
s=re.sub(r'^/\* escala-version:[^*]+\*/\n?','',s,count=1)
p.write_text('/* escala-version:1.4.98 */\n'+s,encoding='utf-8')
p=root/'sistema.html'
if p.exists():
    s=p.read_text(encoding='utf-8')
    s,n=re.subn(r'(<script[^>]+src="/assets/index-[^"?]+\.js)(?:\?[^"]*)?(")',
          lambda m:m.group(1)+'?v=1.4.98'+m.group(2),s,count=1)
    if n!=1:raise RuntimeError('Main site script anchor missing')
    p.write_text(s,encoding='utf-8')
(root/'ATUALIZACAO-v1.4.98.md').write_text("""# Escala de Propósito v1.4.98 — WhatsApp: MENU e respostas 1/2 mais rápidas

- As respostas do **MENU** e das opções **1, 2, 3, 4 e 5** passam a utilizar um caminho de transporte separado para mensagens interativas.
- O limite da conexão com a Evolution para estas respostas é de 7 segundos, com limite de conexão de 3 segundos, evitando ficar preso em diversas tentativas de 25 segundos no webhook.
- Erros temporários continuam sendo registrados e podem ser recuperados pelo CRON existente após a conexão voltar. A recuperação também usa limite de 7 segundos por tentativa para não bloquear o CRON por tanto tempo.
- Registros do transporte incluem o tempo gasto (duration_ms) e o marcador interactive_fast_path para ajudar a identificar o gargalo.
- Os envios em massa, lembretes e notificações continuam com suas próprias configurações de tentativa, sem alterações.
- Nenhuma mudança na lógica de confirmação da escala, nos números do menu, na identificação de voluntários ou nos grupos.
- Importante: se a Evolution API estiver desconectada ou inacessível, nem este ajuste consegue enviar imediatamente; é necessário corrigir a conexão da API na VPS.
- Testes automáticos validam a sintaxe e a política de tempo. O desempenho em produção depende da disponibilidade real da Evolution API.
""",encoding='utf-8')
print('WhatsApp interactive fast path v1.4.98 applied')
