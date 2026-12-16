"""QR code do Pix da tela "Donate a coffee": gera o texto do Pix (BR Code)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "navegador"))
from qrcode import qr  # noqa: F401 (gerar_arte.py desenha)

CHAVE = "+5513982171904"  # chave celular sempre com +55
NOME, CIDADE = "KALERIA HOSTSERVER", "BRASIL"  # so enfeite: o banco mostra o nome verdadeiro do dono da chave


def texto_pix():
    """Pix copia e cola, sem valor: quem paga escolhe quanto."""
    def c(id_, v):
        return f"{id_}{len(v):02d}{v}"
    t = (c("00", "01") + c("26", c("00", "br.gov.bcb.pix") + c("01", CHAVE)) + c("52", "0000") + c("53", "986")
         + c("58", "BR") + c("59", NOME) + c("60", CIDADE) + c("62", c("05", "***")) + "6304")
    crc = 0xFFFF
    for b in t.encode():
        crc ^= b << 8
        for _ in range(8):
            crc = (crc << 1 ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return f"{t}{crc:04X}"


if __name__ == "__main__":
    print(texto_pix())
