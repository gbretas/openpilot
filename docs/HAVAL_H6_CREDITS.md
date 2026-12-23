# Haval H6 (GWM): créditos

O port do Haval H6 é trabalho destas pessoas. Os commits do Marco, do Breno, do nGoline e do Alexandre Sato estão no histórico com a autoria original. Os do Sato entraram por um merge que não muda o código.

| Pessoa | GitHub | Contribuição | Origem |
|---|---|---|---|
| Marco Ribeiro | [elmarculino](https://github.com/elmarculino) | Port MK4 (direção por ângulo) refeito sobre o openpilot 1.0: car port, DBC, safety do panda, conferência do engate com o panda e o gesto único de engate (modo Padrão) | [openpilot `mk4-v1`](https://github.com/elmarculino/openpilot/tree/mk4-v1), [opendbc `mk4-v1`](https://github.com/elmarculino/opendbc/tree/mk4-v1) |
| Breno | [brenobelol25-afk](https://github.com/brenobelol25-afk) | Variante "flex" para o PHEV19 2027: gestos na alavanca (modo Flex), re-arm do EPS, ajustes de direção e longitudinal, as quatro distâncias separadas do estilo, interruptor do autospeed, velocidade escolhida sempre na tela do comma | [openpilot `h6-flex-v19`](https://github.com/brenobelol25-afk/openpilot/tree/h6-flex-v19), [opendbc `h6-flex-v18`](https://github.com/brenobelol25-afk/opendbc/tree/h6-flex-v18) |
| Níckolas Goline | [nGoline](https://github.com/nGoline) | Port próprio do PHEV19 no openpilot 1.0. Desse port vieram a velocidade do openpilot no painel do carro, o fim do aviso de mãos fora enquanto engatado e o envio de cada frame da câmera uma única vez. A lei longitudinal e a parada e arrancada desse port são a referência para comparar | [opendbc `gwm-v1.0`](https://github.com/ngoline/opendbc/tree/gwm-v1.0), [`gwm-haval-h6-phev-mk4`](https://github.com/ngoline/opendbc/tree/gwm-haval-h6-phev-mk4) |
| Alexandre Sato | [AlexandreSato](https://github.com/AlexandreSato) | Suporte inicial ao Haval H6 (MK3, torque), base de todos os ports. Também o desenho do engate: o openpilot não depende do ACC da câmera nem sai quando ela sai | [commaai/opendbc#3263](https://github.com/commaai/opendbc/pull/3263), [opendbc `upstream_port-haval-h6`](https://github.com/AlexandreSato/opendbc/tree/upstream_port-haval-h6), [openpilot `mici-haval`](https://github.com/AlexandreSato/openpilot/tree/mici-haval) |

Os rlogs do Breno (12,5 h) confirmaram o DBC, os CRCs e a frequência das mensagens: [resumo](../pendencias/logs-breno-phev19.md).

O CRC do 0xC7 e o do bloco traseiro do 0x13B também foram conferidos com o [proyy/zhpilot](https://github.com/proyy/zhpilot), branch `openpilot-1.0`, commit `3217c8a2e` (MIT). O MK4 de lá vem do commit `310fc59d5` do Níckolas Goline. [O que veio de cada um](../pendencias/zhpilot.md).

Também ajudou: Otavio Bonder ([otaviobonder](https://github.com/otaviobonder)), autor do [commaai/opendbc#3841](https://github.com/commaai/opendbc/pull/3841), outro port do MK3.
