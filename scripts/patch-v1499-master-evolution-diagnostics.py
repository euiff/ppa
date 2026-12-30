from pathlib import Path
import re
root=Path('pkg')
(root/'api'/'whatsapp-diagnose-v1499.php').write_text(
 Path('runtime/v1499/api/whatsapp-diagnose-v1499.php').read_text(encoding='utf-8'),
 encoding='utf-8'
)
(root/'master-whatsapp-diagnose-v1499.js').write_text(
 Path('runtime/v1499/master-whatsapp-diagnose-v1499.js').read_text(encoding='utf-8'),
 encoding='utf-8'
)
p=root/'sistema.html'
html=p.read_text(encoding='utf-8')
if 'master-whatsapp-diagnose-v1499.js' not in html:
 html=html.replace('</body>','<script defer src="/master-whatsapp-diagnose-v1499.js?v=1.4.99"></script>\n</body>',1)
if 'master-whatsapp-diagnose-v1499.js' not in html:raise RuntimeError('Script de diagnóstico não instalado')
html,n=re.subn(r'(<script[^>]+src="/assets/index-[^"?]+\.js)(?:\?[^"]*)?(")',
  lambda m:m.group(1)+'?v=1.4.99'+m.group(2),html,count=1)
if n!=1:raise RuntimeError('Assets principais não localizados')
p.write_text(html,encoding='utf-8')

p=root/'sw.js'
sw=p.read_text(encoding='utf-8')
sw=re.sub(r'^/\* escala-version:[^*]+\*/\n?','',sw,count=1)
p.write_text('/* escala-version:1.4.99 */\n'+sw,encoding='utf-8')
(root/'VERSION').write_text('1.4.99\n',encoding='utf-8')
(root/'ATUALIZACAO-v1.4.99.md').write_text("""# Escala de Propósito v1.4.99 — Diagnóstico Evolution API e reparo do webhook

**Constatação técnica (30/12/2026):**
- O site Escala de Propósito respondeu HTTP 200 (~0,82 s) nos testes públicos.
- O endpoint do webhook respondeu HTTP 401 sem credencial (~0,81 s), como esperado para acesso protegido.
- A Evolution API respondeu HTTP 200 (~1,23 s) na raiz e HTTP 401 sem apikey (~0,82 s). Portanto, as páginas públicas estão acessíveis, mas isso NÃO comprova que a instância WhatsApp esteja conectada.
- Os erros anteriores mostram 'Operation timed out after 25001 milliseconds with 0 bytes received' e ausência/demora de resposta às opções MENU/1/2.

**Novidade para o MASTER:**
- Novo painel 'Diagnóstico WhatsApp / Evolution' nas páginas Logs e erros e Config. Global.
- Botão Diagnosticar agora consulta, a partir do servidor cPanel com as credenciais já configuradas, o endpoint autenticado de status da instância Evolution.
- Exibe estado, tempo da consulta, situação do webhook de entrada, do roteador de menus e do CRON, sem expor token, API key ou telefone.
- Botão Reparar webhook re-registra o endereço do webhook de mensagens na Evolution API, após confirmação do MASTER.
- A consulta é restrita ao MASTER autenticado, utiliza HTTPS e não é pública.
- Se a instância estiver desconectada, é necessário restabelecer a sessão no Evolution Manager; esse passo não pode ser realizado apenas pelo script do Escala sem autenticação/QR.
- Mantidas regras de MENU, confirmações 1 e 2, grupos, CRON, notificações e Holyrics.
- O pacote foi verificado em testes automatizados. As credenciais, conexão e mensagens reais só podem ser validadas na instalação cPanel, não pelo GitHub.
""",encoding='utf-8')
print('v1.4.99 MASTER diagnostics installed')
