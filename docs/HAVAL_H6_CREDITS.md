# Haval H6 (GWM) — créditos

O port do Haval H6 nesta branch (`h6-mk4`) é trabalho destas pessoas. Os commits delas estão no histórico com a autoria original.

| Pessoa | GitHub | Contribuição | Origem |
|---|---|---|---|
| Marco Ribeiro | [elmarculino](https://github.com/elmarculino) | Port MK4 (direção por ângulo) refeito sobre o openpilot 1.0: car port, DBC MK4, safety GWM do panda, MADS-lite, gesto único de engate (modo Padrão). O freio que mantinha a direção foi trocado pelo padrão da comma | [openpilot `mk4-v1`](https://github.com/elmarculino/openpilot/tree/mk4-v1), [opendbc `mk4-v1`](https://github.com/elmarculino/opendbc/tree/mk4-v1) |
| Breno | [brenobelol25-afk](https://github.com/brenobelol25-afk) | Variante "flex" para o H6 PHEV19 2027: três gestos na alavanca (modo Flex), re-arm do EPS, ajustes de direção e longitudinal, velocidade setada sempre na tela | [openpilot `h6-flex-v18`](https://github.com/brenobelol25-afk/openpilot/tree/h6-flex-v18), [opendbc `h6-flex-v18`](https://github.com/brenobelol25-afk/opendbc/tree/h6-flex-v18) |
| Níckolas Goline | [nGoline](https://github.com/nGoline) | Port do H6 PHEV19 MK4 no openpilot 1.0, lei longitudinal ajustada ao carro, parada e arrancada, envio de cada frame da câmera uma única vez | [opendbc `gwm-v1.0`](https://github.com/nGoline/opendbc/tree/gwm-v1.0), [`gwm-haval-h6-phev-mk4`](https://github.com/nGoline/opendbc/tree/gwm-haval-h6-phev-mk4) |
| Alexandre Sato | [AlexandreSato](https://github.com/AlexandreSato) | Suporte inicial ao Haval H6 (MK3, torque), base de todos os ports | [commaai/opendbc#3263](https://github.com/commaai/opendbc/pull/3263) |

Também ajudou: Otavio Bonder ([otaviobonder](https://github.com/otaviobonder)), autor do [commaai/opendbc#3841](https://github.com/commaai/opendbc/pull/3841), outro port do MK3.
