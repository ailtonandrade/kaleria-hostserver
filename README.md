# Kaleria HostServer

Um servidor baseado em OpenTibia que funciona como um mundo do Minecraft: você abre o jogo, cria um mundo no seu PC e chama os amigos da mesma rede. Cada um pode levar uma cópia do próprio personagem.

## Como funciona

| Parte | O que faz |
|---|---|
| `Kaleria HostServer.exe` | Abre o jogo e cria a permissão no firewall (`instalador/Kaleria.cs`) |
| `kaleria.py` | Roda escondido e atende a tela inicial do cliente |
| `nucleo.py` | Liga banco e servidor, anuncia o mundo na rede, controla senha e limite, copia personagens |
| `cliente/modules/client_hostserver` | Tela inicial, lista de mundos e janela Chamar amigos |
| `ferramentas/` | Desenha logo, botões e o tema da HUD (precisa de Pillow e numpy) |

Portas, só na rede local: TCP 7171, 7172 e 8088; UDP 8089.

## Montar o projeto

O repositório tem só o código deste projeto. O resto vem dos projetos originais:

1. `servidor/`: [Canary](https://github.com/opentibiabr/canary) 3.2.0 para Windows, com o mapa, e `instalador/config.lua` no lugar do `config.lua`
2. `cliente/`: [OTClient](https://github.com/opentibiabr/otclient) 4.2 e os assets 13.40; os arquivos de `cliente/` daqui vão por cima
3. `runtime/mysql/`: MySQL 8.0. `runtime/python/`: Python 3.12 embutível
4. `downloads/otclient-src.zip`: código do OTClient 4.2, usado pelo tema
5. `python ferramentas/tema.py` e `python ferramentas/gerar_arte.py`
6. `instalador/montar.ps1` gera o instalador em `saida/` (precisa do Inno Setup 6)

## Licenças

Canary e MySQL são GPL-2.0 e o OTClient é MIT. Gráficos, sons e a marca Tibia pertencem à CipSoft e não estão neste repositório. O instalador não leva as músicas e os sons originais. Projeto de fã, sem ligação com a CipSoft.
