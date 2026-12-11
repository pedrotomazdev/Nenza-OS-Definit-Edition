"""Configuracao da autenticacao do uploader HTTP local."""

SENHA = None


def iniciar():
    global SENHA

    try:
        from secrets import WEBREPL_PASSWORD
    except ImportError:
        print("[OTA] Defina WEBREPL_PASSWORD em secrets.py para habilitar")
        return

    if (not isinstance(WEBREPL_PASSWORD, str) or len(WEBREPL_PASSWORD) < 8
            or WEBREPL_PASSWORD == "TROQUE_POR_UMA_SENHA_FORTE"):
        print("[OTA] Defina uma senha com pelo menos 8 caracteres em secrets.py")
        return

    SENHA = WEBREPL_PASSWORD.encode()
    print("[OTA] Upload local habilitado em /ota, porta 8089")
