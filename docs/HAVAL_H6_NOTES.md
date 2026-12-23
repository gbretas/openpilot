# Haval H6 MK4: notas do port

Base: commaai/openpilot master + o port do Marco. O submódulo `opendbc_repo` vem de `gbretas/opendbc`. Veja também: [créditos](HAVAL_H6_CREDITS.md), [roteiro de testes no carro](VALIDACAO_PHEV35.md), [pendências](../pendencias/ideias.md) e [roadmap](../ROADMAP.md).

## Branches

| Branch | Uso |
|---|---|
| `h6-mk4` | estável, a que vai no carro |
| `h6-mk4-dev` | testes |

As duas saem do mesmo commit. O comma baixa sozinho o que for publicado na branch instalada e aplica ao reiniciar: na `h6-mk4` só entra o que pode ir para o carro.

## Instalar no comma four

1. Deixe o comma com Wi-Fi e energia estáveis. São mais de 1 GB de download.
2. Se já houver um openpilot instalado: Settings → software → **uninstall openpilot**.
3. Na tela de instalação, escolha **custom software** e digite `installer.comma.ai/gbretas/h6-mk4`.
4. Espere sem desligar da energia. O comma baixa tudo, atualiza o sistema dele (AGNOS) se não for a versão 20.8 e compila o openpilot e o firmware do panda na primeira partida. O tempo de compilação ainda não foi medido; [outro fork](https://github.com/byu208/openpilot) que também compila no aparelho fala em 10 a 15 min, com a barra parada por alguns minutos.
5. Confira em Settings → software: `h6-mk4` e o commit esperado.
6. **Antes de ligar o carro**, siga o [roteiro de testes](VALIDACAO_PHEV35.md): a instalação vem com o openpilot habilitado.

O ACC do openpilot depende de **alpha longitudinal**, em Settings → developer. A opção só aparece depois que o carro foi ligado uma vez com o comma conectado.

## PHEV19 (onde o port foi feito) × PHEV35 (o carro do Gustavo)

Os valores no código vieram do PHEV19 2026/27: os carros do Marco, do Breno e do nGoline. O PHEV35 nunca foi testado, e tudo o que está pendente na tabela precisa das rotas dele.

| Item | Valor atual (PHEV19) | PHEV35 |
|---|---|---|
| Firmware | `0x7e0`: `3612100XEB83000 / S013A01XKN34003` (`opendbc/car/gwm/fingerprints.py`) | pendente |
| Fingerprint CAN | dois, de 71 e 78 IDs (`fingerprints.py`): um PHEV19 difere do outro | pendente; comparar IDs e tamanhos |
| Identificação | automática, pelas mensagens CAN: 32 de 32 partidas do carro do Breno, sem forçar nada. A consulta de firmware vem antes e, sem resposta, atrasa cada partida em uns 9 s | se o conjunto de IDs for outro, o carro aparece como não reconhecido e o openpilot só grava, sem atuar. Aí falta acrescentar o fingerprint dele |
| CAN IDs de controle | 0xA1, 0xB5, 0xC7, 0x120, 0x12B, 0x13B, 0x143, 0x147, 0x23D, 0x254, 0x2AB | pendente |
| Massa | o opendbc atual não tem campo de massa; o que entra é a posição do centro de massa (`centerToFrontRatio` 0,420) | pendente |
| Entre-eixos / steerRatio | 2,738 m / 18,0, repetidos no `gwm.h` (`GWM_ANGLE_STEERING_PARAMS`) | pendente; os dois lugares precisam bater |
| Limite de ângulo | 360° no panda e no `CarControllerParams` | pendente |
| Resposta da direção e do longitudinal | direção, gás, freio e regeneração ajustados no PHEV19 | pendente |

## Como capturar do PHEV35

Scripts do próprio openpilot, rodados por SSH no comma, em `/data/openpilot`:

1. **Firmware.** Com o carro ligado e **parado**: `python3 tools/scripts/car/fw_versions.py --debug --brand gwm`. Guarde a saída inteira, mesmo vazia. Ela traz o número do chassi (VIN): apague antes de compartilhar. Depois, desligue e ligue o carro, porque o script deixa o panda em modo de diagnóstico.
2. **CAN ao vivo.** Com **enable openpilot** desligado: `python3 tools/scripts/get_fingerprint.py`, por pelo menos 30 s.
3. **CAN de uma rota.** Alternativa: `python3 tools/scripts/fingerprint_from_route.py "<dongle>/<rota>"`.
4. **Rotas.** 20 a 30 min com **enable openpilot** desligado: partida e parada em semáforo, curvas fechadas devagar, estrada a 60-100 km/h. Depois, com o carro parado em local seguro, cada gesto da alavanca, botão do volante, freio e acelerador isolado, com alguns segundos entre eles.
5. **Compartilhar.** No comma connect, preserve a rota, libere os rlogs e mande o ID `dongle/rota`.

Para analisar: `openpilot/tools/cabana` com o DBC `gwm_haval_h6_mk4_generated` e `openpilot/tools/plotjuggler`.

## Ligar e desligar

**Desligar é igual nos dois modos:** freio ou qualquer toque para cima na alavanca desliga direção e ACC. O panda também corta, por conta própria. Soltar o freio não religa nada, e nenhum gesto liga com o freio pressionado.

Os modos só mudam como se **liga**, sempre em D e com o carro andando:

| Gesto na alavanca, para baixo | Padrão | Flex |
|---|---|---|
| Toque leve, e solta | nada | só direção |
| Puxão até o fim | direção e ACC | só ACC; se a direção já estava ligada, os dois |
| Dois puxões até o fim em 1 s | direção e ACC | direção e ACC |
| Puxão até o fim, segurando 0,8 s | direção e ACC | volta ao que estava ligado antes de desligar |

- **Onde escolher:** no comma four, Settings → driving → **engage mode**. No comma 3X, Settings → Toggles → **Engage Mode**. Só aparece no MK4, não muda com o openpilot engatado e reinicia o openpilot se o carro estiver ligado. O carro sai no Padrão.
- **Na tela, no Flex:** com só uma das partes ligada, o openpilot aparece como quando o motorista assume: volante branco em vez de verde no comma four, borda cinza no comma 3X.
- **Flex com alpha longitudinal desligado:** o ACC é o original do carro. Um puxão liga só ele, com o openpilot desligado; dois ligam também a direção. O toque leve não desliga o ACC original: use o freio ou a alavanca para cima.
- **O Flex nunca rodou num carro com este código.** Os gestos são os do Breno, mas no fork dele o freio não desligava a direção.

No código: param `GwmEngageMode` (0 Padrão, 1 Flex), `mk4_stalk.py` lê os gestos, `gwm_flex.py` guarda o que está ligado e o panda confere os mesmos gestos.

## Volante: quando o motorista assume

A EPS segura o ângulo pedido e não tem limite de força, então o openpilot solta o pedido quando o motorista gira o volante (`mk4_lat_latch.py`). Ele continua engatado.

- **Solta:** torque acima de 130 por 0,1 s, ou acima de 170 na hora.
- **Volta a esterçar:** pelo menos 1 s depois, com o volante a menos de 30° do centro e quase parado. Depois de assumir numa curva longa ou rotatória, ele só volta quando o volante endireita.
- **Troca de faixa:** com a seta ligada, o empurrão para o lado dela inicia a troca e não conta como assumir, até 220.

De onde vêm os números: replay de 16 viagens do Marco, 238 min engatado. A espera fixa de 1 s devolvia o volante no meio da curva 141 vezes; com as regras acima, nenhuma.

## Painel e avisos

- **Velocidade:** com o ACC do openpilot ligado, a velocidade escolhida nele aparece no painel do carro (0x2AB, byte 22).
- **Mãos fora do volante:** enquanto o openpilot está engatado, o aviso do carro some (0x23D, byte 19). Quem vigia o motorista é a câmera do comma.
- **Falha da direção elétrica (EPS):** quando ela para de seguir o pedido, o openpilot o solta por 0,3 s e pede de novo, até 3 vezes. Se não resolver em até 2,5 s, vira o aviso "Steering Assist Temporarily Unavailable" e o openpilot desengata.
- **ACC original:** o mesmo puxão da alavanca liga o ACC da câmera. Quando o openpilot desliga, ele cancela esse ACC também, inclusive com o carro parado por ele.
- **Freio de estacionamento:** o carro não informa, então o openpilot não sabe se está puxado.

## O que o panda confere e limita

- **CRC e contador** de tudo que ele usa do carro, incluindo as rodas traseiras. A exceção é o freio 0x120 do MK4, que não tem nenhum dos dois: por isso o panda também lê o freio no 0xB5, que tem.
- **Freio e gás no MK4:** solto é `BRAKE_CMD` -41 e o panda aceita até 66 contagens a partir daí. Sem gás é `GAS_CMD` 0.
- **Nunca juntos:** gás só com `BRAKE_OR_GAS_REQ` 12; freio só com 13 ou 25 (segurar parado). Desligado, só passa o quadro ocioso.
- **Direção:** até 360°, com passo e aceleração lateral limitados pela velocidade.
- **Marcha:** o panda não confere, como nas outras marcas. Quem exige D é o openpilot.

`safetyParam`: `LONG_CONTROL` 1, `MK4` 2, `FLEX_ENGAGE` 4 (`GwmSafetyFlags`).

## Limites conhecidos

- **AEB:** com o ACC do openpilot habilitado, o 0x143 da câmera não chega ao carro, nem com o openpilot desligado. Se a frenagem automática de emergência usar essa mensagem, ela não funciona. Nenhum log tem um acionamento para confirmar.
- **Curva fechada abaixo de 30 km/h:** o limite de 0,6° por quadro (30°/s) segura o comando. É o primeiro ajuste a testar no carro; Breno e nGoline usam 2° ou mais.
- **Subida:** na arrancada o freio solta de uma vez, como no ACC original, e o carro pode recuar um pouco.
- **Atraso na partida:** a consulta de firmware sem resposta leva uns 9 s, e só depois o carro é reconhecido.
