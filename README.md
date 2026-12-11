# Nenza OS Light 1.2 — Painel embarcado Nenza Corp

Firmware em **MicroPython** para uma **ESP32 DevKit V1** com display OLED SSD1306 de 128 × 64 pixels, três botões e encoder opcional. A placa monitora o **NenzaHub**, executa ações do **Ultimate Nenza** e oferece gráficos, modo foco e animações.

> **Estado desta versão** — Firmware modular com validação em computador. Os testes na ESP32 e as medições de memória estão pendentes.

## Alterações desta versão

- A abertura da Nenza dura até 920 ms antes de revelar o painel. Entradas físicas interrompem a abertura.
- O motor usa o tempo decorrido e limita a atualização do OLED a até 25 quadros/s. A composição das transições reserva dois buffers de 1 KiB.

- O relógio de Brasília sincroniza via NTP quando há internet e mostra traços enquanto a data do RTC estiver indisponível.
- Painel com relógio ampliado, logo Nenza, bateria do NenzaHub, conexão, ping, temperatura e pressão do BMP280. Qualquer botão abre o menu a partir da tela inicial ou do descanso de tela.
- Firmware dividido em módulos de configuração, periféricos, telas, animações, monitoramento e transporte HTTP. A thread de rede continua separada do loop do OLED.
- Gráficos com buffer circular de 60 amostras e reutilização do buffer de desenho. O cliente HTTP fecha o socket antes de decodificar o JSON. O diagnóstico de memória pode ser ativado em `config.py`.
- Portal Wi-Fi acessível em **Configurações → Configurar Wi-Fi**. O OLED mostra a rede, a senha temporária e o IP. O formulário salva a configuração em `secrets.json`, com `secrets.py` como reserva.
- Remoção das opções **Chuck Norris**, **Testar conexão** e **Minimizar Nenza**. Se **Testar conexão** ou **Minimizar Nenza** era o favorito, o atalho passa a abrir **Ultimate Nenza**. Os demais favoritos mantêm a ação original. O gráfico de ping do NenzaHub continua disponível.

## Funcionalidades

### Monitoramento do NenzaHub

- Conecta-se à rede Wi-Fi configurada e consulta periodicamente a API HTTP indicada por `API_URL`.
- Atualiza os dados a cada **15 segundos**.
- Apresenta seis telas: **NenzaHub**, **CPU**, **Memória**, **Rede**, **Bateria** e **Disco**.
- Mostra estados de conexão como `CONECTANDO`, `LIVE`, `ALERTA`, `SEM WIFI`, `API FALHOU` e `ERRO REDE`.
- Preserva o último conjunto de telas recebido quando a API deixa de responder, exibindo a indicação de cache.
- Mantém até **60 amostras** para gráficos de ping, temperatura da CPU e uso de RAM.

### Controle remoto do PC

Envia comandos HTTP para o serviço **NenzaBuddy**, na porta **8085**, utilizando autenticação por token. O menu inclui ações para:

- Abrir o Ultimate Nenza.
- Abrir Chrome, Brave e Discord.
- Acionar NenzaHub, NenzaHome e NenzaLab.

Os nomes dos comandos são enviados conforme os identificadores definidos em `MENU`. A execução depende de um serviço externo que aceite `POST /nenzabuddy/commands/<comando>` e responda com JSON.

### Interface e recursos locais

- O painel exibe temperatura local em °C e pressão local em hPa. Traços indicam leituras indisponíveis.
- Em **Gráficos**, navegue até **TEMP AMB** e **PRESS** para ver os 60 pontos mais recentes do BMP280 armazenados em `/api/meteorologia/historico`. A ESP32 consulta o histórico a cada minuto no host do NenzaHub, na porta `WEATHER_PORT` (8084 por padrão), e mantém os últimos pontos recebidos se a consulta falhar.
- Com uma leitura válida e Wi-Fi conectado, a ESP32 envia temperatura e pressão para `/api/meteorologia/leituras` imediatamente e depois a cada 5 minutos. `WEATHER_TOKEN` em `secrets.py` é opcional; sem ele, o POST é enviado sem cabeçalho de autenticação.
- Em **Gráficos**, depois de **PRESS**, a tela **VOLTIMETRO** mostra a leitura analógica da GPIO 34 e até 60 amostras locais. Para o divisor de dois resistores iguais de 10 kΩ, o firmware multiplica a leitura do ADC por 2. Na primeira linha, **L:** é o valor lido sem correção e **E:** é o estimado (L menos `OFFSET_VOLTIMETRO_V`, 0,3 V por padrão); o gráfico acompanha o valor estimado. Ambas as leituras são aproximadas.
- Com a ESP32 conectada ao Wi-Fi, o painel do voltímetro fica disponível em `http://<IP-da-ESP32>:8089/voltagem`. O IP e a URL aparecem no console serial como `[WEB] Painel: ...`; o painel atualiza a cada segundo e mostra a leitura, a estimativa corrigida e um gráfico recente.
- Em **Clima**, use os botões anterior e próximo para navegar entre a tendência de pressão de 1 h e 3 h, altitude estimada, taxa térmica em °C/h, estatísticas de temperatura e pressão de 24 h e o indicador experimental. Use o botão do meio para voltar ao menu.
- Menu em carrossel com ícones em pixel art, transições entre telas e navegação durante o movimento.
- Navegação por três botões físicos: anterior, confirmar e próximo.
- Favoritos persistentes para atalhos de comandos do PC.
- Animação de descanso e favorito persistentes por **NVS**.
- Temporizador de foco de **25 minutos**.
- Descanso de tela após **60 segundos** de inatividade. Em **Configurações → Animação**, escolha Gatinho, Nenza DVD, VU USB, Espectro USB, Onda USB, Partículas, Estrelas, Ondas, Geometria, Olhos ou Logo. Use o botão do meio para salvar.

### Métricas de clima

As tendências comparam médias de blocos completos de 10 minutos separados por 1 ou 3 horas. A primeira comparação fica disponível após 1 h 10 min ou 3 h 10 min, conforme a janela. As estatísticas incluem mínima, máxima, média ponderada pelo número de leituras e amplitude (máxima menos mínima). A tela mostra quantos dos últimos 144 blocos completos têm dados. O histórico funciona sem rede, fica em RAM e recomeça ao reiniciar a placa.

A altitude usa a pressão medida e a referência configurável `PRESSAO_NIVEL_MAR_HPA` em `config.py`, inicialmente 1013,25 hPa. Para estimar a altitude local com menor erro, a referência deve refletir a pressão local reduzida ao nível do mar. [Equação de altitude de pressão do National Weather Service](https://www.weather.gov/epz/wxcalc_pressurealtitude)

O indicador experimental sinaliza possível instabilidade quando a pressão cai pelo menos 2 hPa em 3 h e a temperatura cai pelo menos 0,5 °C/h. Quando as duas sobem pelo menos esses valores, indica possível melhora. As demais combinações aparecem como sem sinal claro. Os limiares são heurísticos e o indicador não prevê chuva.

### Onda USB

O programa que captura o áudio no PC deve enviar uma linha `WAVE:1:<hex>\n` pela mesma serial USB usada pelo espectro. O campo `<hex>` contém 128 dígitos hexadecimais, dois por cada uma das 64 amostras mono em ordem temporal. Use amostras de um mesmo trecho antes da FFT, com valores de 0 a 255 e silêncio em 128 (`80` em hexadecimal).

Envie até 25 quadros por segundo. Os quadros de onda podem intercalar com `SPEC` e `MEDIA`. O OLED limpa a última forma de onda após 1,5 segundo sem receber um quadro válido.

### Comandos VU por Wi-Fi

O mesmo receptor de comandos também escuta UDP na porta **4210**, preservando a entrada serial USB. A placa entra na rede usando as credenciais de `secrets.py` ou de `/secrets.json`; conecte o computador à mesma rede local. A ESP32 responde `VU:PING` com `VU:READY\n` ao IP e à porta de origem. Os comandos VU, SPEC, WAVE e MEDIA usam os mesmos formatos da serial e podem ser enviados em várias linhas dentro de um datagrama.

Para manter o endereço estável, consulte o IP atual no roteador ou no console serial e crie uma reserva DHCP para o endereço MAC da ESP32. Também é possível configurar um IP fixo fora do intervalo DHCP do roteador, depois de conferir gateway e máscara. Evite configurar ao mesmo tempo um endereço estático na ESP32 e uma reserva que atribua outro endereço.

### Envio de arquivos pela rede local

O endereço `http://<IP-da-ESP32>:8089/ota` abre o uploader local, hospedado no próprio firmware. Ele usa a senha `WEBREPL_PASSWORD` de `secrets.py`, aceita vários arquivos `.py` e `.html` e grava na raiz da placa. `secrets.py`, `boot.py` e `webrepl_cfg.py` são protegidos contra substituição pela página. O envio atualiza arquivos da aplicação; não regrava o firmware MicroPython nem a partição de boot. Use a página apenas na rede local confiável, pois HTTP não cifra a senha.

1. Para a primeira instalação, conecte por USB e envie `main.py`, `animacoes.py`, `vu_serial.py`, `ota.py`, `painel_web.py`, `portal_config.py` e `interface.html` à raiz da ESP32. Configure `WEBREPL_PASSWORD` em `secrets.py` e envie esse arquivo por USB.
2. Reinicie a placa. No console serial, confirme `[OTA] Upload local habilitado` e copie o IP impresso na URL do painel.
3. No computador conectado à mesma rede, abra `http://<IP-da-ESP32>:8089/ota`, digite a mesma senha de `WEBREPL_PASSWORD`, escolha os arquivos e clique em **Enviar arquivos**.
4. Os arquivos são enviados um a um; `main.py` é enviado por último automaticamente. Depois, clique em **Reiniciar ESP32** para carregar as alterações.

Mantenha um caminho USB para recuperação caso uma atualização interrompida deixe um arquivo incompleto. O uploader grava em arquivo temporário antes de substituir o destino e rejeita nomes com diretórios.

## Hardware e pinagem

A tabela reflete **os pinos usados pelo firmware**; confira as ligações físicas antes de executar.

| Componente | GPIO | Configuração |
| --- | --- | --- |
| OLED SSD1306 — SDA | **5** | `SoftI2C`, endereço `0x3C` |
| OLED SSD1306 — SCL | **18** | `SoftI2C`, 400 kHz |
| BMP280 — SDA | **32** | `I2C(0)`, endereço `0x76` |
| BMP280 — SCL | **27** | `I2C(0)`, 100 kHz |
| Voltímetro — entrada ADC | **34** | Divisor resistivo de 10 kΩ + 10 kΩ |
| Botão anterior | **33** | Entrada com `PULL_UP` |
| Botão do meio | **25** | Entrada com `PULL_UP` |
| Botão próximo | **26** | Entrada com `PULL_UP` |

**Observações elétricas:**

- Os botões usam pull-up interno; o acionamento esperado é entre o GPIO e **GND**.
- **Não aplique 5 V diretamente nos GPIOs da ESP32.**
- Para testar o voltímetro, ligue a tensão positiva ao primeiro resistor de 10 kΩ, o nó entre os resistores à GPIO 34 e o segundo resistor entre esse nó e GND. Ligue o capacitor `103` (10 nF) entre GPIO 34 e GND e una o GND da fonte ao GND da ESP32. Com esse divisor, comece testando com **até 5 V DC**; não use tensão negativa nem exceda esse valor. Não conecte a GPIO diretamente à fonte.
- Alguns GPIOs utilizados também participam de condições de inicialização da ESP32; conexões externas inadequadas podem impedir o boot.

## Controles

O botão 1 (GPIO33) volta, o botão do meio (botão 2, GPIO25) confirma e o botão 3 (GPIO26) avança. Os botões usam pull-up interno e devem ser ligados entre o GPIO e GND.

| Contexto | Botão 1 / 3 | Botão do meio (2) |
| --- | --- | --- |
| Tela inicial ou descanso | Abrir menu | Abrir menu |
| Menu principal | Item anterior / próximo | Abrir item |
| Gráficos e Clima | Página anterior / próxima | Voltar ao menu |
| Configurações | Anterior / próximo ou diminuir / aumentar | Editar, confirmar ou voltar |
| Modo foco | — | Cancelar |
| Tela da API ou resultado de comando | Voltar ao menu e navegar | Voltar ao menu |

Os GPIOs são definidos em `GPIO_BOTOES`, na ordem anterior, meio e próximo. Segure o botão 1 no menu para salvar o comando selecionado como favorito; nos gráficos, segure o botão 1 para executar o favorito. O encoder usa A no GPIO 16 e B no GPIO 17, com entradas pull-up e quatro transições por passo; ele navega nos mesmos contextos dos botões anterior e próximo. Para mudar os pinos ou o número de transições, ajuste `GPIO_ENCODER` e `TRANSICOES_ENCODER`.


## Estrutura do menu

O código define os seguintes itens, nesta ordem:

1. ULTIMATE NENZA
2. STATUS NENZAHUB
3. CPU
4. MEMORIA
5. REDE
6. BATERIA
7. DISCO
8. ABRIR CHROME
9. ABRIR NENZAHUB
10. NENZAHOME
11. NENZALAB
12. ABRIR BRAVE
13. ABRIR DISCORD
14. MODO TRABALHO
15. CONFIGURACOES
16. GRAFICOS
17. TELA INICIAL
18. CLIMA

**Nota:** o item `MODO TRABALHO` inicia o temporizador de foco local; não é um comando HTTP. O item `GRAFICOS` retorna à visualização inicial dos gráficos.

## Arquivos e dependências

### Arquivos locais esperados

```text
/
├── main.py          # Entrada, inicialização e loop de interface
├── config.py        # Constantes e chave de diagnóstico
├── perifericos.py   # Botões e NVS
├── bmp280.py        # Sensor e histórico de temperatura e pressão
├── clima.py         # Cálculos e histórico agregado do BMP280
├── telas.py         # Menu, telas e gráficos
├── movimento.py     # Interpolacao e composicao de transicoes
├── animacoes.py     # Boot e descansos de tela
├── vu_serial.py     # Entrada de audio e metadados por USB
├── ota.py           # Autenticacao do uploader local
├── monitor.py       # Wi-Fi, API, comandos e histórico
├── http_json.py     # Transporte HTTP e decodificação JSON
├── rede_config.py   # Leitura e gravação da configuração de rede
├── portal_config.py # Ponto de acesso e servidor temporários
├── interface.html   # Portal Wi-Fi, painel do voltímetro e uploader OTA
├── painel_web.py    # Servidor do painel do voltímetro
├── diagnostico.py   # Medições opcionais
├── secrets.py       # Configurações privadas de rede e integração
└── ssd1306.py       # Driver MicroPython do OLED
```

O `main.py` utiliza módulos integrados ou normalmente disponíveis em builds compatíveis de MicroPython para ESP32: `machine`, `time`, `esp32`, `_thread`, `network`, `socket` e `json`.

O driver `ssd1306.py` deve estar disponível na placa, salvo se já estiver incluído no firmware utilizado.

### Configuração privada

#### Pelo navegador

1. Envie `rede_config.py`, `portal_config.py` e `interface.html` para a raiz da placa junto com o firmware.
2. Envie também `painel_web.py` para a raiz da placa para habilitar o painel do voltímetro e o uploader de arquivos.
3. Abra **Configurações → Configurar Wi-Fi** e use o botão do meio para confirmar. A ESP32 reinicia direto no portal e mostra `CONFIG WIFI` no OLED.
4. Conecte-se à rede `Nenza-Config` com a senha temporária exibida no OLED. Mantenha a conexão se o celular avisar que a rede está sem internet.
5. Abra no navegador `http://` seguido do IP exibido no OLED. Preencha o Wi-Fi e a URL HTTP do NenzaHub. Para habilitar comandos do PC, preencha o host e o token juntos.
6. Toque em **Salvar e reiniciar**. A placa grava `/secrets.json` e reinicia. Se a nova configuração falhar, volte a **Configurar Wi-Fi** no menu e corrija os campos.

Após a ESP32 conectar à rede, conecte o PC à mesma rede Wi-Fi e abra a URL do painel informada no console serial. O painel é somente leitura e fica acessível aos dispositivos da rede local.

O portal abre antes da thread de monitoramento e fecha ao salvar ou após cinco minutos. A página usa HTTP dentro da rede temporária protegida por WPA2. Os campos começam vazios. Cada envio substitui os cinco valores, e as credenciais ficam armazenadas em texto no sistema de arquivos da placa.

#### Pelo arquivo Python

Na ausência de uma configuração JSON válida, o firmware usa o `secrets.py` existente. Para configurar manualmente por esse arquivo, use estes campos:

```python
WIFI_SSID = "NOME_DA_REDE"
WIFI_PASSWORD = "SENHA_DA_REDE"
WEBREPL_PASSWORD = "SENHA_FORTE_DO_WEBREPL"
API_URL = "http://192.168.1.100:8080/api/health"

NENZA_HOST = "192.168.1.100"
NENZA_TOKEN = "TOKEN_DO_SERVICO"
```

O endereço e a rota acima são **exemplos**. Ajuste `API_URL` para o endpoint real que devolve o JSON esperado pelo painel. O código atual pressupõe URL **HTTP** com caminho e permite porta explícita; não há suporte genérico a URLs HTTPS nesse monitor local.

`NENZA_HOST` e `NENZA_TOKEN` são utilizados nos comandos remotos. Sem eles, a interface indica `SEM CONFIG PC`.

**Segurança:** não publique `secrets.py` em repositórios públicos. Inclua-o no `.gitignore` antes do primeiro commit.

```gitignore
secrets.py
__pycache__/
*.pyc
.env
```

## Formato esperado da API de monitoramento

O firmware espera um objeto JSON com `status` textual e utiliza, quando disponíveis, campos como:

```json
{
  "status": "ok",
  "latency": { "networkPingMs": 12 },
  "uptime": { "systemSeconds": 3600 },
  "cpu": { "cores": 8, "temperature": 45 },
  "thermal": { "averageTemp": 42 },
  "memory": { "usagePercent": 55, "usedMB": 2200, "totalMB": 4000 },
  "wifi": { "ip": "192.168.1.100", "signalPercent": 80, "linkSpeedMbps": 150 },
  "android": {
    "battery": { "percentage": 75, "temperature": 30, "plugged": "PLUGGED" },
    "disk": { "usagePercent": 60, "used": "60 GB", "available": "40 GB" }
  }
}
```

Este JSON é **ilustrativo**, elaborado a partir dos campos acessados pelo código; não é uma especificação oficial do servidor. Valores ausentes são tratados de maneiras diferentes conforme a tela. O campo `status` é obrigatório para que a resposta seja considerada válida.

## Instalação e execução

1. Conecte a placa via USB, interrompa o firmware com Ctrl+C e confirme que o REPL está acessível. Use o Thonny ou uma ferramenta equivalente.
2. Copie para o computador o `main.py` funcional, o driver e os demais arquivos da placa. Guarde a cópia de `secrets.py` em local privado. Registre a versão do MicroPython e confira o espaço com `os.statvfs("/")`.
3. Envie primeiro os novos módulos listados acima. Mantenha as cópias de `secrets.py` e `ssd1306.py` já instaladas, se funcionais. Envie o novo ponto de entrada como `main_novo.py`.
4. No REPL, execute `import main_novo; main_novo.main()` e faça os testes abaixo. Após o teste, interrompa a aplicação e faça um reset para encerrar a thread de teste antes de executar novamente. O reset ainda inicializará o firmware anterior.
5. Com a nova versão validada, interrompa o firmware anterior, renomeie `main.py` para `main_anterior.py` e `main_novo.py` para `main.py`. Reinicie a placa e valide a inicialização automática.
6. Para restaurar, interrompa o novo firmware pelo REPL, renomeie o novo `main.py`, restaure os módulos da mesma versão do backup e devolva `main_anterior.py` ao nome `main.py`. Reinicie. O procedimento usa o sistema de arquivos e preserva o firmware MicroPython e a NVS.

### Validação na placa

- Inicialize a frio e confira OLED, botões, toques longos, favoritos e navegação no menu.
- Percorra as telas e os gráficos. Deixe o histórico ultrapassar 60 amostras e confira a ordem, lacunas em falhas e a reconexão Wi-Fi.
- Teste os comandos remotos em um PC autorizado. Verifique a resposta dos controles durante uma consulta lenta.
- Teste o aviso visual do Pomodoro e as animações. Reinicie para confirmar a persistência das configurações NVS.

### Memória e compatibilidade

- **Flash** — `os.statvfs("/")` mede o espaço do sistema de arquivos. Confira-o antes de transferir a versão de teste e manter a cópia anterior na placa.
- **Compilação no boot** — Cada arquivo fonte é compilado separadamente no import. Módulos menores podem diminuir o pico do compilador. O heap necessário para manter todos os módulos depende do build e do carregamento. Se o pico ocorrer antes da primeira linha de `main.py`, use uma medição no REPL antes de importar o ponto de entrada.
- **Execução** — Pilha da thread, corpo HTTP, árvore JSON e snapshots coexistentes são candidatos a picos. O limite do corpo continua em 16 KiB. Uma linha de cabeçalho ainda usa `readline()`, e o caminho chunked ainda converte o buffer para bytes antes do parse.
- **Medição** — Ative `DIAGNOSTICO_MEMORIA` em `config.py` para registrar heap e flash na inicialização, heap após imports, Wi-Fi, API local e a cada minuto no loop. Os pontos durante o loop amostram o heap sem coleta. Compare a versão original e a nova na mesma placa, com o mesmo build, endpoints e ações. Registre heap antes/depois dos mesmos eventos e falhas observadas. Os logs são amostras do heap MicroPython e podem perder o pico durante compilação. Também não medem diretamente a pilha nativa ou o heap do ESP-IDF.
- **Pré-compilação** — Se o gargalo for a compilação no dispositivo, confira `sys.implementation._mpy` e use o `mpy-cross` compatível com o build da placa. Valide os módulos `.mpy` separadamente e mantenha `main.py` como ponto de entrada. A entrega usa fonte. As constantes continuam em um módulo compartilhado. A aplicação de `const()` merece medição no build alvo, especialmente para valores importados por vários módulos.

## Funcionamento interno

A aplicação combina dois fluxos principais:

- **Loop de interface (`main`)**: inicializa OLED, botões e NVS, lê entradas e redesenha telas conforme necessário.
- **Thread de monitoramento (`atualizar_servidor` / `monitorar_servidor`)**: conecta ao Wi-Fi, consulta periodicamente a API local, atualiza telas e histórico, e processa comandos remotos.

O monitor publica snapshots e mensagens como tuplas. O histórico tem 60 posições em um buffer circular, e a interface copia somente a série exibida para uma lista reutilizada. A trava cobre a escrita e a cópia do histórico. A renderização ocorre após a liberação da trava. O JSON bruto da API fica limitado à função que prepara o snapshot.

A thread mantém as operações bloqueantes de Wi-Fi, DNS, e HTTP fora do loop do OLED. Uma migração para `uasyncio` exigiria operações de rede cooperativas para preservar essa separação. O custo da pilha da thread continua presente.

O cliente HTTP implementado em `consultar_api()` aceita respostas JSON com `Content-Length` e também transferência `chunked`, com limite de corpo de **16.384 bytes**.

## Configurações e valores padrão

| Parâmetro | Valor no código |
| --- | --- |
| Debounce | 30 ms |
| Pressionamento longo | 650 ms |
| Atualização da API | 15 s |
| Histórico de gráficos | 60 amostras |
| Inatividade até descanso de tela | 60 s |
| Temporizador de foco | 25 min |
| Animação inicial | Gatinho |

Configurações salvas em NVS podem substituir os valores iniciais.

## Limitações conhecidas e pontos de atenção

- **Memória:** a quantidade de flash livre e a RAM disponível precisam ser medidas na placa. O tamanho do arquivo, isoladamente, não demonstra qual recurso está esgotado.
- **Concorrência:** o monitoramento usa `_thread` e compartilha variáveis com a interface; futuras mudanças devem preservar consistência e responsividade.
- **Watchdog:** o loop principal alimenta o watchdog da ESP32. Se a aplicação parar de avançar por mais de 8 segundos, a placa reinicia; a causa do reset é impressa no console serial no próximo boot.
- **Rede bloqueante:** DNS, conexões e leitura de respostas podem bloquear a thread de monitoramento até o timeout configurado.
- **Limite de JSON:** respostas maiores que 16 KB são rejeitadas.
- **Dependência externa:** comandos de PC exigem o serviço NenzaBuddy; monitoramento exige API compatível.
- **Atualização segura:** mantenha uma cópia funcional antes de refatorar ou substituir arquivos.

---

**Nenza Corp**  
*𝕾𝖔 𝖞𝖔𝖚 𝖐𝖓𝖔𝖜 𝖎𝖙'𝖘 𝖌𝖔𝖔𝖉 👌*
