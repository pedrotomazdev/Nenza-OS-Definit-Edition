import json
import socket
from time import sleep_ms
from config import OFFSET_VOLTIMETRO_V


PORTA = 8089
LIMITE_LINHA = 512
LIMITE_CABECALHO = 2048
LIMITE_UPLOAD = 256 * 1024
tensao_atual = None
ARQUIVOS_PROTEGIDOS = ("secrets.py", "boot.py", "webrepl_cfg.py")


def publicar_tensao(valor):
    global tensao_atual
    tensao_atual = valor


def ler_linha(cliente):
    linha = bytearray()
    while len(linha) < LIMITE_LINHA:
        caractere = cliente.read(1)
        if not caractere:
            return None
        if caractere == b"\n":
            return bytes(linha).rstrip(b"\r")
        linha.extend(caractere)
    return None


def responder(cliente, status, tipo, corpo):
    cliente.write((
        "HTTP/1.1 {}\r\nContent-Type: {}\r\nContent-Length: {}\r\n"
        "Connection: close\r\nCache-Control: no-store\r\n"
        "X-Content-Type-Options: nosniff\r\n\r\n"
    ).format(status, tipo, len(corpo)).encode())
    cliente.write(corpo)


def pagina(cliente):
    with open("/interface.html", "rb") as arquivo:
        arquivo.seek(0, 2)
        tamanho = arquivo.tell()
        arquivo.seek(0)
        cliente.write((
            "HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
            "Content-Length: {}\r\nConnection: close\r\n"
            "Cache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\n\r\n"
        ).format(tamanho).encode())
        while True:
            bloco = arquivo.read(512)
            if not bloco:
                break
            cliente.write(bloco)


def ler_requisicao(cliente):
    linha = ler_linha(cliente)
    partes = linha.split() if linha else ()
    if len(partes) != 3 or partes[2] not in (b"HTTP/1.0", b"HTTP/1.1"):
        raise ValueError("Requisicao invalida")
    cabecalhos = {}
    total = len(linha) + 2
    while True:
        linha = ler_linha(cliente)
        if linha is None:
            raise ValueError("Cabecalho incompleto")
        total += len(linha) + 2
        if total > LIMITE_CABECALHO:
            raise ValueError("Cabecalho grande")
        if not linha:
            break
        nome, separador, valor = linha.partition(b":")
        nome = nome.lower()
        if not separador or nome in cabecalhos:
            raise ValueError("Cabecalho invalido")
        cabecalhos[nome] = valor.strip()
    return partes[0], partes[1], cabecalhos


def nome_arquivo_valido(nome):
    if (not nome or len(nome) > 64 or nome in ARQUIVOS_PROTEGIDOS
            or nome.startswith(".") or "/" in nome or "\\" in nome):
        return False
    if not nome.endswith((".py", ".html")):
        return False
    # MicroPython nao implementa str.isalnum() em alguns builds ESP32.
    for caractere in nome:
        if not ("a" <= caractere <= "z" or "A" <= caractere <= "Z"
                or "0" <= caractere <= "9" or caractere in "_.-"):
            return False
    return True


def remover_se_existe(caminho):
    import os
    try:
        os.remove(caminho)
    except OSError as erro:
        if erro.args and erro.args[0] != 2:
            raise


def receber_arquivo(cliente, campos, nome):
    import os

    tamanho = campos.get(b"content-length", b"")
    if (not nome_arquivo_valido(nome) or not tamanho.isdigit()
            or len(tamanho) > 7 or not 0 < int(tamanho) <= LIMITE_UPLOAD
            or b"transfer-encoding" in campos):
        raise ValueError("Arquivo ou tamanho invalido")
    restante = int(tamanho)
    total = restante
    destino = "/" + nome
    temporario = destino + ".ota-tmp"
    backup = destino + ".ota-bak"
    remover_se_existe(temporario)
    try:
        with open(temporario, "wb") as arquivo:
            while restante:
                bloco = cliente.read(min(1024, restante))
                if not bloco:
                    raise OSError("Envio interrompido")
                arquivo.write(bloco)
                restante -= len(bloco)
    except Exception:
        remover_se_existe(temporario)
        raise

    havia_destino = False
    try:
        os.stat(destino)
        havia_destino = True
    except OSError as erro:
        if not erro.args or erro.args[0] != 2:
            remover_se_existe(temporario)
            raise
    if havia_destino:
        remover_se_existe(backup)
        os.rename(destino, backup)
    try:
        os.rename(temporario, destino)
    except OSError:
        if havia_destino:
            os.rename(backup, destino)
        remover_se_existe(temporario)
        raise
    if havia_destino:
        remover_se_existe(backup)
    print("[OTA] Arquivo recebido: {} ({} bytes)".format(nome, total))


def atender(cliente):
    from ota import SENHA

    cliente.settimeout(3)
    try:
        metodo, caminho, campos = ler_requisicao(cliente)
    except ValueError:
        responder(cliente, "400 Bad Request", "text/plain; charset=utf-8", b"Requisicao invalida.")
        return False

    if metodo == b"GET" and caminho in (b"/", b"/voltagem", b"/ota"):
        pagina(cliente)
        return False

    if metodo == b"GET" and caminho == b"/api/voltagem":
        valor = tensao_atual
        estimado = None if valor is None else max(0, valor - OFFSET_VOLTIMETRO_V)
        responder(cliente, "200 OK", "application/json; charset=utf-8",
                  json.dumps({"voltage": valor, "estimated": estimado}).encode())
        return False

    if metodo == b"POST" and caminho == b"/api/ota/upload":
        if SENHA is None or campos.get(b"x-ota-password", b"") != SENHA:
            responder(cliente, "401 Unauthorized", "text/plain; charset=utf-8", b"Senha invalida.")
            return False
        try:
            cliente.settimeout(30)
            nome = campos.get(b"x-file-name", b"").decode("ascii")
            print("[OTA] Iniciando envio:", nome)
            receber_arquivo(cliente, campos, nome)
        except (ValueError, UnicodeError):
            responder(cliente, "400 Bad Request", "text/plain; charset=utf-8", b"Arquivo ou tamanho invalido.")
        except OSError as erro:
            print("[OTA] Falha ao gravar arquivo:", erro)
            responder(cliente, "500 Internal Server Error", "text/plain; charset=utf-8", b"Falha ao gravar arquivo.")
        else:
            responder(cliente, "200 OK", "text/plain; charset=utf-8", ("Enviado: " + nome).encode())
        return False

    if metodo == b"POST" and caminho == b"/api/ota/reboot":
        if SENHA is None or campos.get(b"x-ota-password", b"") != SENHA:
            responder(cliente, "401 Unauthorized", "text/plain; charset=utf-8", b"Senha invalida.")
            return False
        responder(cliente, "200 OK", "text/plain; charset=utf-8", b"Reiniciando a ESP32.")
        return True

    responder(cliente, "404 Not Found", "text/plain; charset=utf-8", b"Pagina inexistente.")
    return False


def executar():
    import gc
    import network
    from machine import reset

    servidor = socket.socket()
    try:
        servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        servidor.bind(("0.0.0.0", PORTA))
        servidor.listen(2)
        servidor.settimeout(1)
    except OSError as erro:
        servidor.close()
        print("[WEB] Falha ao iniciar servidor:", erro)
        return

    wifi = network.WLAN(network.STA_IF)
    ultimo_ip = None
    while True:
        if wifi.isconnected():
            ip = wifi.ifconfig()[0]
            if ip != ultimo_ip:
                print("[WEB] Painel: http://{}:{}/voltagem".format(ip, PORTA))
                print("[OTA] Envio local: http://{}:{}/ota".format(ip, PORTA))
                ultimo_ip = ip
        try:
            cliente, _ = servidor.accept()
        except OSError as erro:
            if erro.args and erro.args[0] not in (11, 110, 116):
                print("[WEB] Falha ao aceitar conexao:", erro)
                sleep_ms(100)
            continue
        reiniciar = False
        try:
            reiniciar = atender(cliente)
        except OSError as erro:
            print("[WEB] Falha na requisicao:", erro)
            try:
                responder(cliente, "500 Internal Server Error", "text/plain; charset=utf-8",
                          b"Falha de rede ou de gravacao. Consulte o console serial.")
            except OSError:
                pass
        except Exception as erro:
            print("[WEB] Erro inesperado na requisicao:", repr(erro))
            try:
                responder(cliente, "500 Internal Server Error", "text/plain; charset=utf-8",
                          b"Erro interno. Consulte o console serial.")
            except OSError:
                pass
        finally:
            cliente.close()
            gc.collect()
        if reiniciar:
            sleep_ms(250)
            reset()
