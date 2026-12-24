# Haval H6 MK4: notas do port

Base: commaai/openpilot master + o port do Marco. O submódulo `opendbc_repo` vem de `gbretas/opendbc`. Veja também: [créditos](HAVAL_H6_CREDITS.md), [roteiro de testes no carro](VALIDACAO_PHEV35.md), [pendências](../pendencias/ideias.md) e [roadmap](../ROADMAP.md).

## Branches

| Branch | Uso |
|---|---|
| `h6-mk4` | estável, a que vai no carro |
| `h6-mk4-dev` | testes |

A `h6-mk4-dev` anda na frente: o que ela traz só vai para a `h6-mk4` depois de testado. O comma baixa sozinho o que for publicado na branch instalada e aplica ao reiniciar: na `h6-mk4` só entra o que pode ir para o carro.

## Instalar no comma four

1. Deixe o comma com Wi-Fi e energia estáveis. São mais de 1 GB de download.
2. Se já houver um openpilot instalado: Settings → software → **uninstall openpilot**.
3. Na tela de instalação, escolha **custom software** e digite `installer.comma.ai/gbretas/h6-mk4`.
4. Espere sem desligar da energia. O comma baixa tudo, atualiza o sistema dele (AGNOS) se não for a versão 20.8 e compila o openpilot e o firmware do panda na primeira partida. O tempo de compilação ainda não foi medido; [outro fork](https://github.com/byu208/openpilot) que também compila no aparelho fala em 10 a 15 min, com a barra parada por alguns minutos.
5. Confira em Settings → software: `h6-mk4` e o commit esperado.
6. **Antes de ligar o carro**, siga o [roteiro de testes](VALIDACAO_PHEV35.md): a instalação vem com o openpilot habilitado.

O ACC do openpilot depende de **alpha longitudinal**, em Settings → developer. A opção só aparece depois que o carro foi ligado uma vez com o comma conectado. **Ele é experimental neste carro e vem desligado:** leia antes os [limites conhecidos](#limites-conhecidos). Desligado, o ACC e o freio automático são os originais.

Este firmware do panda só existe em build de desenvolvimento, como toda marca que ainda não está no openpilot oficial. Num build de release (`tools/release`), o H6 vira dashcam: grava e não atua.

## PHEV19 (onde o port foi feito) × PHEV35 (o carro do Gustavo)

Os valores no código vieram do PHEV19 2026/27: os carros do Marco, do Breno e do nGoline. O PHEV35 nunca foi testado, e tudo o que está pendente na tabela precisa das rotas dele.

| Item | Valor atual (PHEV19) | PHEV35 |
|---|---|---|
| Firmware | `0x7e0`: `3612100XEB83000 / S013A01XKN34003` (`opendbc/car/gwm/fingerprints.py`) | pendente |
| Fingerprint CAN | dois, de 71 e 79 IDs (`fingerprints.py`): um PHEV19 difere do outro | pendente; comparar IDs e tamanhos |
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

- **Segurar não religa depois de uma falha:** se o openpilot desengatar no meio do puxão, solte a alavanca e puxe de novo.
- **Onde escolher:** no comma four, Settings → driving → **engage mode**. No comma 3X, Settings → Toggles → **Engage Mode**. Só aparece no MK4, não muda com o openpilot engatado e reinicia o openpilot se o carro estiver ligado. O carro sai no Padrão.
- **Na tela, no Flex:** com só uma das partes ligada, o openpilot aparece como quando o motorista assume: volante branco em vez de verde no comma four, borda cinza no comma 3X.
- **Acelerar não desliga:** ao soltar o pedal, o ACC do openpilot volta sozinho, nos dois modos. Só desliga se você ligar "Disengage on Accelerator Pedal" nas configurações.
- **Para e anda:** com o ACC do openpilot, o carro para e sai sozinho com o da frente. Se você pisar no freio, desliga tudo e não sai.
- **Toque leve com o ACC do openpilot ligado:** desliga o ACC e deixa só a direção. Com o carro parado, não muda nada: o ACC segue segurando o freio. Para desligar parado, use o freio ou a alavanca para cima.
- **Flex com alpha longitudinal desligado:** o ACC é o original do carro. Um puxão liga só ele, com o openpilot desligado; dois ligam também a direção. O toque leve não desliga o ACC original: use o freio ou a alavanca para cima.
- **O Flex nunca rodou num carro com este código.** Os gestos são os do Breno, mas no fork dele o freio não desligava a direção.

No código: param `GwmEngageMode` (0 Padrão, 1 Flex), `mk4_stalk.py` lê os gestos, `gwm_flex.py` guarda o que está ligado e o panda confere os mesmos gestos.

## Distância e estilo do ACC do openpilot

São dois ajustes separados, como no fork do Breno:

| Traços no painel | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Tempo até o carro da frente | 1,25 s | 1,45 s | 1,75 s | 2,1 s |
| A 60 km/h, em simulação | 26 m | 29 m | 34 m | 40 m |

- **Distância:** botões de distância do volante. O openpilot segue os traços do painel, que o carro guarda de uma viagem para outra. Com o ACC desligado, os botões não mudam nada.
- **Estilo:** Settings → **driving personality**. Muda só a reação: Relaxed é o mais suave, Aggressive acelera e reage mais forte. Muda também a espera quando [o carro da frente sai da faixa](#carro-da-frente-saindo-da-faixa). Para seguir colado sem arrancada brusca: 1 traço com Standard ou Relaxed.
- **Confira o estilo ao atualizar.** Antes, os botões do volante trocavam o estilo: quem usava 1 traço ficou com Aggressive gravado no comma.
- Parado, fica a uns 5 m do carro da frente.

No código: `distance_sync_events` (`interface.py`), `gwmState.followDistance` e `GWM_MK4_T_FOLLOW` (`longitudinal_planner.py`). `STOP_DISTANCE` e `COMFORT_BRAKE` (`long_mpc.py`) mudaram para todos os carros deste branch.

### O quanto cada estilo acelera

Com estrada livre e o [autospeed](#autospeed) ligado, o openpilot soma um reforço à aceleração que o modelo pede:

| | Aggressive | Standard | Relaxed |
|---|---|---|---|
| Parte fixa | 0,3 m/s² | 0,15 m/s² | 0 |
| Parte proporcional | 40% (era 20%) | 10% | 0 |
| O modelo pede 1,0 m/s²; o carro recebe | 1,7 m/s² (era 1,5) | 1,25 m/s² | 1,0 m/s² |

- **Só o Aggressive mudou.** Os 40% são o maior valor que achamos publicado num fork (opção mais forte do StarPilot). Standard e Relaxed são os do openpilot.
- **Entra aos poucos, sai na hora:** no Aggressive o reforço sobe no máximo 0,5 m/s³. Some quando o plano do modelo desacelera ou chega uma curva.
- **O teto continua em 2,0 m/s²,** no planejador e no panda.
- **Com o modelo freando, o reforço é o mesmo de antes:** só a parte fixa.
- **Com o autospeed desligado nada disso vale:** os três estilos já vão a 2,0 m/s² em estrada livre.
- Vale para todos os carros deste branch e nunca rodou num carro. As medidas: [logs do Breno](../pendencias/logs-breno-phev19.md#aggressive-mais-forte).

No código: `accel_boost.py`.

## Carro da frente saindo da faixa

**O openpilot espera o carro terminar de sair antes de acelerar, e acelera aos poucos.** A câmera larga o carro da frente cedo, com ele ainda saindo; antes, o openpilot acelerava na hora.

Quem escolhe é o estilo (**driving personality**), porque é ele que muda a reação. Os traços do volante continuam só com a distância:

| | Aggressive | Standard | Relaxed |
|---|---|---|---|
| Espera sem acelerar mais | 1,0 s | 1,5 s | 2,5 s |
| Dos carros largados cedo que saíram, já tinham saído inteiros ao fim da espera | 52% | 76% | 94% |
| Depois, a aceleração sobe | 1,5 m/s³ | 1,0 m/s³ | 0,6 m/s³ |
| Passa de 1 m/s², em simulação | 1,7 s | 2,5 s | 4,3 s |

- **Ele volta para a sua faixa:** o openpilot o segue assim que a câmera o vê de novo, ainda perto da mesma velocidade.
- **A espera só segura o acelerador.** Nunca freia nem segura uma freada. O freio continua igual e desliga tudo.
- **Se já estava acelerando** atrás do carro, mantém a mesma aceleração durante a espera.
- **Parado,** continua com o freio até o fim da espera, para não recuar na subida.
- **Com a seta ligada ou trocando de faixa, não espera:** a ultrapassagem não fica lenta.
- **Não vale para** carro que a câmera seguiu por 1 s ou menos, nem para um que entra na sua frente.

**Acelerar e logo depois frear forte**, nas mesmas 288 vezes em que a câmera largou o carro da frente, em simulação com os logs do PHEV19 e o autospeed desligado:

| | Aggressive | Standard | Relaxed |
|---|---|---|---|
| Freada além de -2 m/s², antes → agora | 28 → 18 | 21 → 8 | 20 → 6 |
| Além de -3 m/s² | 16 → 8 | 9 → 0 | 7 → 0 |

As que sobram são quase todas atrás de carro que estava mesmo parando. Com o autospeed ligado eram 4 em cada estilo; agora são 3, 1 e 0.

- **O que custa:** quando o carro saiu mesmo, 4 s depois você está uns 6, 9 e 14 km/h mais lento que antes (Aggressive, Standard, Relaxed; autospeed desligado).
- **Curva:** às vezes a câmera segue um carro da faixa ao lado. Quando o larga, o openpilot demora de 2 a 4 s para acelerar, umas 4 vezes por hora. Não freia por isso.
- **Só a câmera decide.** A distância que o ACC original calcula (0x2AB) não é usada: nos logs quase não melhorou o resultado, e ninguém sabe ainda se ela existe igual no PHEV35.
- Nunca rodou num carro. As medidas: [logs do Breno](../pendencias/logs-breno-phev19.md#carro-da-frente-saindo-da-faixa).

No código: `lead_exit.py`, mais um limite de aceleração em `longitudinal_planner.py`.

## Autospeed

Settings → **autospeed**, ligado por padrão. Só aparece com o ACC do openpilot e só muda com o openpilot desligado.

| | Ligado | Desligado |
|---|---|---|
| Sinal vermelho | para | **não para** |
| Curva | [reduz antes](#curva-em-estrada) | **não reduz** |
| Carro da frente e velocidade escolhida | segue | segue |

- **Desligado, parado atrás de um carro:** quando ele sai, o seu sai junto, mesmo com o sinal vermelho. Sem carro à frente, acelera até 2 m/s².
- Funciona como no fork do Breno, que dirige com ele desligado desde a v13. O "slow for curves" (SCC-V) de lá não veio: é um ajuste separado e estava desligado em todas as rotas dele. O que ele faria está nas [pendências](../pendencias/ideias.md#código).

No código: `H6Autospeed`, `gwmState.autospeed` e o candidato `e2e` em `longitudinal_planner.py`.

## Curva em estrada

**Ele começa a reduzir uns 6 s antes, de leve, e nunca freia mais que -1,2 m/s² por causa da curva.** Nas mesmas curvas dos logs, o ACC original chegou a -2,6. Se isso não bastar, ele avisa **"Slow Down, Sharp Curve Ahead"** e quem freia é você. Nada disso rodou num carro ainda.

Quem reduz, só com o **autospeed** ligado, é o mais lento destes três:

1. **O modelo**, com a aceleração que ele pede.
2. **O conforto:** para cada ponto do caminho que o modelo vê, a frenagem constante que chega lá a 2,7 m/s² de lado.
3. **O limite da direção:** a mesma conta com 3,0 m/s². De longe o modelo mostra só parte da curva (tabela abaixo), então ela conta com até 75% a mais e começa antes.

Os dois últimos ficam em `curve_speed.py`, com o teto de -1,2, entram e saem a 1 m/s³ e também seguram o gás na entrada. Substituem a regra da comma, que somava até -0,5 m/s² só depois de ver 2,8 m/s² nos próximos 6 s.

**O aviso toca em qualquer modo**, também só com a direção ligada ou com o autospeed desligado, quando a curva pede mais que esses -1,2 para caber nos 3,0. Nesses dois casos **o carro não freia sozinho**. Nos logs (342 min) ele teria tocado 34 vezes, 31 delas com razão.

As mesmas 46 curvas dos logs que pediam redução, com entrada a 40 km/h ou mais, em simulação:

| | Começou a reduzir | Antes do ponto mais fechado | Faltou reduzir | Reduziu a mais |
|---|---|---|---|---|
| Regra da comma | 34 | 5,0 s | 3,5 km/h | 0 |
| **Agora** | **43** | **6,0 s** | **0,3 km/h** | **0** |

Medianas, contra 2,5 m/s² no ponto mais fechado. Nas 19 acima de 80 km/h: de 10 para 17 curvas, de 2,8 para 7,0 s antes, e o que falta cai de 6,3 km/h para 0,5. Em 6 das 46 ainda passaria de 3,1 m/s² (com a regra da comma, 16): ali o aviso toca e você freia. Em 51,6 min de reta acima de 60 km/h, 1,5 s de freada leve à toa. O método e o ACC original: [logs do Breno](../pendencias/logs-breno-phev19.md#curvas-em-estrada).

| A 120 km/h, pista plana, em simulação, com o que o modelo vê nos logs | Raio 200 m | 250 m | 300 m | 350 m |
|---|---|---|---|---|
| Velocidade que a direção segura (3,0 m/s²) | 88 km/h | 99 km/h | 108 km/h | 117 km/h |
| **Entrada na curva** | **90 km/h** | **98 km/h** | **105 km/h** | **111 km/h** |
| Entrada com a pior visão (última linha da próxima tabela) | 103 km/h | 105 km/h | 107 km/h | 112 km/h |
| O aviso toca antes da curva | 4,5 s | 3,7 s | 2,6 s | 1,7 s |

| Distância até o ponto mais fechado | 200 m | 150 m | 100 m | 75 m | 50 m |
|---|---|---|---|---|---|
| Quanto da curva o plano mostra, entrada a 100 km/h ou mais (6 curvas) | 43% | 54% | 67% | 79% | 93% |
| Idem, 80 a 100 km/h (cerca de 50 curvas; 21 a 200 m) | 19% | 31% | 69% | 78% | 93% |

Com a pior visão, os raios de 200 e 250 m passam do que a direção segura: **sem você frear, o carro abre**.

- **O freio é contido de propósito,** para não frear mais que o ACC original. Para fazer o raio de 250 m são 150 m a -1,2 m/s². Até -3,0, a pior entrada nos 200 m cairia de 103 para 88 km/h.
- **Se a curva passar de 3,0 m/s²,** o openpilot não esterça mais e o carro abre. O aviso "Take Control" da comma só vem depois de 1 s assim, e se faltar mais de 20% da curva.
- **Carro parado à frente:** só a câmera procura; o port não lê radar. Nos logs, o mais longe que ela mediu acima de 80 km/h foi 124 m. Parar de 120 km/h a -3,5 m/s² leva 159 m, sem contar a reação: **não dá**.
- **O que falta provar:** os logs têm só 12 s com o ACC do openpilot acima de 100 km/h, todos no PHEV19, com o autospeed desligado e um modelo mais antigo que o deste branch. Esta redução nunca rodou num carro.

Medidas das curvas reais: [logs do Breno](../pendencias/logs-breno-phev19.md#curvas-em-estrada).

## Volante: quando o motorista assume

A EPS segura o ângulo pedido e não tem limite de força, então o openpilot solta o pedido quando o motorista gira o volante (`mk4_lat_latch.py`). Ele continua engatado.

- **Solta:** torque acima de 130 por 0,1 s, ou acima de 170 na hora.
- **Volta a esterçar:** pelo menos 1 s depois, com o volante a menos de 30° do centro e quase parado. Depois de assumir numa curva longa ou rotatória, ele só volta quando o volante endireita.
- **Troca de faixa:** com a seta ligada, o empurrão para o lado dela inicia a troca e não conta como assumir, até 220.

De onde vêm os números: replay de 16 viagens do Marco, 238 min engatado. A espera fixa de 1 s devolvia o volante no meio da curva 141 vezes; com as regras acima, nenhuma.

## Troca de faixa e ponto cego

Seta e um toque no volante para o lado dela, como em qualquer openpilot. Com a luz do ponto cego acesa daquele lado, a troca **não começa**.

Se a luz acender **no meio da troca**, o openpilot cancela:

- **Aviso:** tela vermelha "TAKE CONTROL, Lane Change Canceled: Car in Blindspot", com o som crítico, por uns 4 s. Assuma o volante.
- **Volta:** ele pede a faixa de origem por 1 s e depois só centraliza. Para tentar de novo é preciso outro toque no volante, mesmo com a luz já apagada.
- **O outro lado não conta:** só cancela a luz do lado para onde o carro vai.
- **O freio** continua desligando tudo, também no meio da troca ou da volta.

**Até onde ele volta:** simulação com o modelo real em vídeo de rodovia, 55 a 112 km/h, nos dois sentidos. A linha fica a uns 1,7 m do centro da faixa.

| Quanto o carro já tinha andado para o lado | Voltou à faixa de origem |
|---|---|
| até 0,8 m (ainda inteiro na faixa) | 46 de 46 |
| 0,9 a 1,1 m (encostando na linha) | 12 de 13 |
| 1,2 a 1,6 m (já em cima da linha) | 5 de 19 |
| mais de 1,6 m (o centro já passou) | 0 de 30: ele termina a troca |

- **Sem manobra brusca:** até 1,6 m/s² de lado. Ao voltar, passou no máximo 0,5 m do centro da faixa, sem sair dela.
- **Da linha em diante, quem evita a batida é você.** O aviso toca do mesmo jeito.
- **Pista de 3 faixas:** depois que o carro passou da linha, a luz pode ser de alguém na faixa seguinte. O aviso toca igual e o carro fica na faixa nova.
- Nunca rodou num carro. O que o radar mostra: [logs do Breno](../pendencias/logs-breno-phev19.md#ponto-cego-0x16f).

## Painel e avisos

- **Velocidade:** com o ACC do openpilot ligado, a velocidade escolhida nele aparece no painel do carro (0x2AB, byte 22).
- **Mãos fora do volante:** enquanto o openpilot está engatado, o aviso do carro some (0x23D, byte 19). Quem vigia o motorista é a câmera do comma.
- **Falha da direção elétrica (EPS):** quando ela para de seguir o pedido, o openpilot o solta por 0,3 s e pede de novo, até 3 vezes. Se não resolver em até 2,5 s, vira o aviso "Steering Assist Temporarily Unavailable" e o openpilot desengata.
- **ACC original:** o mesmo puxão da alavanca liga o ACC da câmera. Quando o openpilot desliga, ele cancela esse ACC também, inclusive com o carro parado por ele. Com alpha longitudinal ligado, cancela também 0,5 s depois de um puxão que o openpilot recusou.
- **A câmera largou o ACC:** o openpilot ignora e continua com tudo o que estava ligado, como no port do Alexandre Sato. O painel do carro pode apitar e apagar o ícone do ACC: vale o que está na tela do comma. Só você desliga: freio, alavanca para cima ou cancelar. A exceção é a câmera acusar falha do ACC (`CRUISE_STATE_2` 0, nunca visto andando): "Cruise Fault", e o openpilot desengata.
- **O carro recusou o freio do ACC:** o módulo de freio pode parar de aceitar o freio do ACC por 6 a 20 s, e continua aceitando o gás. Aparece "Take Control of the Pedals", com som: **freie você**. O openpilot para de acelerar, segue na direção e retoma o ACC sozinho quando o módulo volta; se você pisar no freio, desliga tudo, como sempre. Nos logs do PHEV19 isso só veio depois de mensagens com contador quebrado, que este port não manda ([números](../pendencias/logs-breno-phev19.md#8-longitudinal-do-fork)).
- **Freio de estacionamento:** o carro não informa, então o openpilot não sabe se está puxado.

## O que o panda confere e limita

- **CRC e contador** de tudo que ele usa do carro, incluindo as rodas traseiras, cujo contador tem de andar junto com o das dianteiras. A exceção é o freio 0x120 do MK4, que não tem nenhum dos dois: por isso o panda também lê o freio no 0xB5, que tem.
- **Freio e gás no MK4:** solto é `BRAKE_CMD` -41 e o panda aceita até 66 contagens a partir daí. Sem gás é `GAS_CMD` 0, e o máximo é 3192 (2 m/s² no PHEV19).
- **Nunca juntos:** gás só com `BRAKE_OR_GAS_REQ` 12; freio só com 13 ou 25 (segurar parado). Desligado, só passa o quadro ocioso.
- **Tração ou regeneração no MK4:** com gás ou freio pedido, `BRAKE_GAS_STATE` e `BRAKE_GAS_STATE_2` só passam nos dois pares que a câmera usa.
- **Modos de direção:** os limites são os mesmos em todos. O modo muda como o openpilot chega lá, nunca o máximo.
- **Direção:** até 360°, com passo e aceleração lateral limitados pela velocidade.
- **Mão no volante no MK4:** com mais de 2,2 Nm para o mesmo lado por 0,12 s, o panda bloqueia o comando de direção, mesmo que o openpilot insista. O openpilot solta antes: 1,3 Nm por 0,1 s ou 1,7 Nm na hora (2,2 Nm a favor de uma troca de faixa).
- **O que não limita, como as outras marcas:** a rapidez com que gás e freio mudam. Quem suaviza é o openpilot.
- **Marcha:** o panda não confere, como nas outras marcas. Quem exige D é o openpilot.

`safetyParam`: `LONG_CONTROL` 1, `MK4` 2, `FLEX_ENGAGE` 4 (`GwmSafetyFlags`).

## Limites conhecidos

- **ACC do openpilot (alpha longitudinal):** experimental. Além do AEB, abaixo, o carro pode recusar o freio do ACC (ver Painel e avisos), e gás e freio só foram medidos no PHEV19.
- **AEB:** os alertas de colisão da câmera vão pelo 0x18B, que o port nunca toca. Num log, o carro freou sozinho 40 ms depois dele, com o ACC do openpilot ligado. A frenagem de emergência em força total nunca foi gravada: se ela também usar o freio do 0x143, não funciona com alpha longitudinal ligado, nem com o openpilot desengatado. Com alpha longitudinal desligado, o 0x143 passa intacto. **Conte só com o seu pé.**
- **Curva fechada abaixo de 30 km/h:** o limite de 0,6° por quadro (30°/s) atrasa o volante. Os logs não provam que um limite maior melhora no carro: falta o [teste A/B](../pendencias/ideias.md#código).
- **Curva fechada a 110-120 km/h:** o modelo vê a curva tarde. A [redução](#curva-em-estrada) é leve e pode não bastar abaixo de 300 m de raio. Quando o aviso tocar, freie.
- **Subida:** na arrancada o freio solta de uma vez, como no ACC original, e o carro pode recuar um pouco.
- **Atraso na partida:** a consulta de firmware sem resposta leva uns 9 s, e só depois o carro é reconhecido.
