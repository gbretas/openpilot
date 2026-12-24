# Logs do Breno (H6 MK4 PHEV19): o que confirmam e o que mudou no port

**O carro é o PHEV19 2026/27. O PHEV35 não foi medido aqui.** Nenhum número abaixo vale para o PHEV35 sem conferir (seção 9).

- Conjunto: 42 rotas, 764 segmentos, 12,5 h de CAN, 4,07 h de direção e 3,55 h de longitudinal do openpilot, lidos inteiros.
- O Breno dirigiu com o fork dele. O nosso código foi medido em replay: o CAN gravado entrando no nosso CarInterface e no nosso panda.
- `r28--13` é o segmento 13 da rota 28. Os logs não estão no repositório.

## Resumo

| # | Pergunta | Resposta |
|---|---|---|
| 1 | CRC e contador | Todos confirmados em 100% dos frames. O 0x120 não tem nem CRC nem contador. |
| 2 | Frequência | Nada intermitente. Pior caso: 4 períodos perdidos, e o limite do CANParser é 10. |
| 3 | Identificação | O fingerprint que havia reconhecia 0 de 32 partidas. Com o novo, 32 de 32. |
| 4 | Replay | 29,1 M de frames, zero rejeitados, zero `canValid` falso, zero divergência entre carstate e panda. Com os processos do openpilot em malha fechada, nos modos Padrão e Flex: zero mensagens bloqueadas. |
| 5 | Câmera | `BRAKE_CMD` -41 sempre que ela não freia. Parada, espera e saída medidas. |
| 6 | Escalas | `STEERING_RATE` 0,2 confirmado. `SPEED_REAL` é a velocidade que o ACC persegue. |
| 7 | EPS | A recusa vem de salto no contador e só passa soltando o pedido. |
| 8 | Longitudinal do fork | 95 paradas. Velocidade enviada ao painel igual à do openpilot em 100% dos frames. |
| 9 | PHEV19 × PHEV35 | Lista de conferência na seção 9. |

## O que mudou no port

| Achado | Correção (opendbc) |
|---|---|
| CRC e contador de 0xC7, 0xB5 e das rodas traseiras (0x13B) | conferidos no panda e no parser |
| O freio também está no 0xB5 (byte 27, bit 0) | freio = 0x120 ou 0xB5, no panda e no carstate |
| Sem gás, a câmera manda `GAS_CMD` 0; mandávamos 192, que é gás | 0 quando não acelera |
| O PHEV19 do Breno não era reconhecido | segundo fingerprint |
| Na espera parada, a câmera informa estado 2 em 89% dos frames: desligar o openpilot não desligava o ACC original | o cancelamento também vale quando ela segura o carro (`BRAKE_OR_GAS_REQ` 25) |
| A EPS nunca voltou com o pedido mantido (0 de 75) | o re-arm age em 0,4 s em qualquer caso; antes esperava 1,5 s com a roda perto do plano |
| O módulo de freio às vezes recusa o freio do ACC, e o 0x137 avisa (seção 8) | aviso para o motorista assumir os pedais, sem desligar a direção. A câmera largar o ACC sozinha não desliga mais nada |
| O mapa de gás entregava 1,5 vez o pedido (abaixo) | 3000 contagens em 2 m/s², em vez de 4577; o teto do panda desceu junto, de 4769 para 3192 |
| Freio leve passa do pedido: sai -0,37 m/s² pedindo -0,24 e -0,52 pedindo -0,42. De -1 em diante sai o que se pede | tabela do Breno para pedidos leves, e freio só a partir de -0,15 (era -0,08). Nos 212 min de planos dele, as trocas entre gás e freio caem de 9,6 para 7,3 por minuto |
| A mensagem 0x4A faltava no fingerprint (seção 3) | acrescentada |
| O ponto cego direito era lido um bit fora do lugar ([0x16F](#ponto-cego-0x16f)) | posição corrigida no DBC |
| Comentários do DBC errados (`RATE_DIRECTION`, `SPEED_REAL`, estados 4, 17 e 24) | corrigidos |

**Não mudou, porque só o carro resolve:**

- **Limites de direção em baixa velocidade.** Só a primeira versão do fork (3 rotas, 6,6 min sem mão até 45 km/h) usou os nossos 0,6° por frame e 4° de folga, e sem filtro. Dobrar o passo não mudou a oscilação. Em simulação, 1,0° com 6° reduz o atraso só em curva fechada. Falta o [teste A/B no carro](ideias.md#código).

**Gás em alta: a tendência da primeira análise estava errada.** Ela dizia que o carro responde menos em alta. Era a subida: a câmera acelera mais nela. Descontada a inclinação da rua, a resposta é a mesma em qualquer velocidade (131 min, 38 rotas):

| km/h | 5–20 | 20–40 | 40–60 | 60–80 | 80–100 | 100–130 |
|---|---|---|---|---|---|---|
| m/s² por 1000 contagens | 0,65 | 0,67 | 0,67 | 0,66 | 0,63 | 0,68 (só 1 min) |
| pedindo 1,0, com o mapa antigo | 1,54 | 1,54 | 1,51 | 1,46 | 1,30 | 1,36 |

Com 3000 contagens, o erro cai de 0,203 para 0,142 m/s² (rms, deixando uma rota de fora por vez). O pico da aceleração na simulação cai de 1,44 para 1,09 vez o pedido. Não foi medido em carro.

## 1. CRC e contador

Todos os CRCs bateram em 100% dos frames. Poly 0x1D, primeiro byte do bloco sobre os 7 seguintes. Contadores de 0 a 14.

| Mensagem | Byte do CRC: xor | Frames |
|---|---|---|
| 0xC7 | 0: **22** | 902.462 |
| 0xB5 | 0: 5B, 8: 31, 16: 9E, **24: FB** (cobre 25 a 31), 32: 53, 40: 73, 48: F4 | 4.512.291 |
| 0x13B | 0: 7F, 8: F9, 24: 0D, **40: 1A** (rodas traseiras) | 2.256.162 |
| 0x60 | 0: F3, 8: **95**, 16: AE, 24: 3A, 32: 5F, 40: 79, 48: BF | 4.512.289 |
| 0x147 | 0: CE, 8: **61**, 16: F5 | 2.256.072 |
| 0xA1 | 0: 2D | 4.512.332 |
| 0x221 | 0: **B5** | 2.256.136 |
| 0x319 | 0: **13** | 902.443 |
| 0x351 | 0: **E7** | 90.246 |
| 0x12B | 8: 9B, 16: 34 | 2.255.931 |
| 0x143 | 0: 26, 8: EF, 16: 8A, 24: 87 | 2.255.942 |
| 0x2AB | 8: 25, 16: 40, 24: A7, 32: 69, 40: 0C, 48: 4D (este bloco sem contador) | 451.190 |
| 0x23D | 8: 51, 16: 66, 24: 03, 32: AC | 902.378 |
| 0x137 | 24: 70 (cobre `BRAKE_PRESSURE`) | 2.256.159 |
| 0x103 | 24: 52 | 2.256.081 |

- O byte 15 é contador válido no 0x60 e no 0x147.
- **0x120: sem CRC e sem contador.** Só existem dois conteúdos em 2,26 M de frames: `00 02 00…` solto e `00 0A 00…` pressionado. O "xor que muda" era o CRC desses dois conteúdos.
- 0x254: sem CRC e sem contador.
- **Freio protegido no 0xB5**, byte 27 bit 0: 2.457 apertos, todos encontrados nas duas mensagens. O 0xB5 chega 20 ms depois (mediana; p99 de 30 a 31 ms).
- **Frame perdido × irregularidade:** nenhuma irregularidade. São 79 buracos de 20 a 30 ms que atingem todas as mensagens juntas: 21 no início do log, 35 na troca de modo do panda e 23 no fim da rota. Nenhum no meio da condução.

## 2. Frequência

| Mensagem | Média (Hz) | Pior intervalo (ms) |
|---|---|---|
| 0x60, 0xA1, 0xB5 | 100 | 40, 40, 41 |
| 0x120, 0x13B, 0x147, 0x221 | 50 | 50, 47, 49, 51 |
| 0x16F, 0x103, 0x137 | 50 | 53, 51, 47 |
| 0x12B, 0x143 (câmera) | 50 | 44, 47 |
| 0xC7, 0x254, 0x319, 0x23D | 20 | 106, 108, 109, 99 |
| 0x2AB, 0x2D6 | 10 | 196, 200 |
| 0x351 | 2 | 513 |

- Inclui parado, P, ligar e desligar. Nenhuma mensagem é intermitente a ponto de invalidar o CANParser (10 períodos) ou o panda (1 s).
- Ao ligar: a câmera aparece até 340 ms depois do primeiro pacote, o cinto até 520 ms. O nosso CarInterface fica válido em no máximo 0,51 s (mediana 0,28 s).
- O fork tem dois segmentos longos com `canValid` falso (r20 e r21). É bug do fork, que validava um contador inexistente no 0x120. O nosso port não valida.

## 3. Identificação

- 0xB5 (64 bytes) e 0xC7 (8 bytes) estão no bus 0 em 42 de 42 rotas. O bus 1 é vazio.
- No bus 0 deste carro e fora do primeiro fingerprint: 0x348 e 0x461 (32 de 32 partidas); 0x1DA, 0x1ED, 0x1EE e 0x467 (10); 0x77A (11); 0x1E9 (4); 0x7BA (3).
- No primeiro fingerprint (do carro do Marco, também PHEV19) e nunca vistos no do Breno: 0xF0 e 0x203. **Dois PHEV19 têm conjuntos diferentes.**
- **0x7BA (1978) com 16, 20 e 48 bytes não são carros nem partidas diferentes.** É a câmera respondendo a leituras de diagnóstico do próprio carro (pedidas no 0x77A), com os três tamanhos na mesma partida, em até 3 s. Não há ID estável que acompanhe só o de 20 ou só o de 48: os 71 IDs comuns a todas as partidas já estão no fingerprint grande.
- **Por que as entradas `{1978: 20}` e `{1978: 48}` continuam curtas:** o openpilot confere cada mensagem contra a união de todas as entradas do carro. Completá-las com mais IDs não muda nenhum resultado (0 falhas em 1.312 janelas dos dois jeitos), e tirá-las perde 22 dessas janelas. Quem impede atuar no carro errado é a exigência do 0xB5 e do 0xC7, que nenhum MK3 envia.
- **0x4A (74), 8 bytes:** rajadas de 0,5 s no meio de 5 das 42 rotas. Se o openpilot ligasse nesse instante, o carro não era reconhecido (5 de 5; com o ID novo, 0 de 5).
- Nenhum MK3 vira MK4 (180 janelas de 3 rotas), e nenhuma outra marca tem 1978 ou 74.
- FW: o fork força a plataforma e pula a consulta (`fingerprintSource` fixo, 0,0 s de consulta nas 32 partidas). **Os logs não dizem se este carro responde à consulta de firmware.**
- Versões: openpilot 0.11.1, 0.11.2 e 1.0, fork do Breno da v1 à v18, comma "mici".

## 4. Replay no nosso código

Todas as 42 rotas, com longitudinal + MK4, sem e com `FLEX_ENGAGE`.

| Verificação | Resultado |
|---|---|
| Frames nas RX checks, por modo | 29.101.879, **0 rejeitados** |
| Passos do CarInterface | 4.406.524, **0 com `canValid` falso** (após 3 s) |
| Ticks do panda | 44.638, 0 inválidos, 0 falhas de relé |
| `controls_allowed` com freio pressionado | nunca, em 912.378 frames (0x120 e 0xB5) |
| `controls_allowed` com UP | nunca, em 559 frames |
| Freio, gás e movimento, carstate × panda | **0 diferenças** |

- Liberações sem flex: 233, todas no batente da alavanca com o freio solto (6 com o carro parado). Com flex: 231 no batente e 27 ao soltar o toque leve.
- Quedas sem flex: 127 por freio, 36 por cancelamento e 11 por UP. Nenhuma outra causa.
- Engates no carstate: 375. O panda não recusou nenhum.
- Marcha não dá para comparar: o panda não lê marcha.
- **Checagem corrompida:** virando um bit nos blocos protegidos de 0xC7, 0xB5 e 0x13B, o panda e o CANParser recusam o frame. No 0x120 os dois aceitam, porque não há CRC.
- **Transmissão** (nosso carcontroller com os pedidos gravados do fork): em todas as rotas, 1,87 M de mensagens com o openpilot engajado e **0 bloqueadas**. Desengajado, 18 bloqueadas, todas nos últimos 40 ms da rota, quando o relé volta. Depois das correções, refeito em 185 segmentos: 0 bloqueadas engajado, 1 no desligamento.

**Processos reais do openpilot em malha fechada** (`process_replay` com card, selfdrived, controlsd, plannerd e radard; com longitudinal), nos 245 segmentos com puxão da alavanca que têm `carParams`:

| Verificação | Padrão | Flex |
|---|---|---|
| Carro reconhecido e fora de dashcam | 245 de 245 | 245 de 245 |
| Engates do openpilot | 226 | 233 |
| Atraso do openpilot atrás do panda, ao ligar e ao desligar | até 0,02 s | até 0,02 s |
| Desligamentos por freio ou alavanca | 62 | 77 |
| Engatado sem o panda permitir | nunca por mais de 1 passo (0,01 s) | igual |
| Direção ou ACC sem o gesto que liga cada um | não se aplica | nunca |
| Mensagens enviadas | 2.617.007, **0 bloqueadas** | 2.593.499, **0 bloqueadas** |
| Direção, gás ou freio pedidos com o freio pressionado | nenhum | nenhum |

- No Padrão, o panda liberou 14 vezes sem o openpilot engatar: 10 com o carro parado, abaixo de 2 km/h ou em R, 3 com erro de comunicação no replay e 1 no primeiro segundo do segmento. É o esperado: o openpilot exige D, andando e sem erro.
- No Padrão, 18 desligamentos por "Steering Assist Temporarily Unavailable". Em 15, o fork não estava pedindo direção no log, então a EPS gravada não tinha como obedecer. Em 3, a EPS recusava o pedido de verdade, e o alerta é o esperado.
- O replay usa o carro gravado: a roda e a velocidade não respondem ao nosso comando.

## 5. O que a câmera manda (2,26 M de frames)

| REQ | Significado | `BRAKE_CMD` | `GAS_CMD` |
|---|---|---|---|
| 4, 8 | inativo | −41 | 0 |
| 12 | gás | −41 | 0 a 7.450 |
| 13 | freio | −138 a −23 | 0 |
| 25 | segurando parado | até −81 | 0 |
| 20 | motorista no acelerador | −41 | — |
| 17 | largando o ACC sozinha | sobe até −41 | — |

- **`BRAKE_CMD` é −41 em todos os frames em que ela não freia. Confirmado.**
- Freio: aceleração ≈ 0,0485 × `BRAKE_CMD` + 1,89 m/s² (correlação 0,954). O nosso mapa usa 0,053 por contagem, cerca de 10% de diferença.
- O nosso limite de −107 cobre 99,93% dos frames de freio da câmera. O nosso limite de gás cobre 97,5% dos frames de gás.
- REQ 17 apareceu 2 vezes (r15--42 e r27--22), com o longitudinal do openpilot ligado e sem ação do motorista. Causa não visível.

**Parada do ACC original** (29 paradas sem freio do motorista):

| Momento | `BRAKE_CMD` |
|---|---|
| 1 s antes de parar | −45 |
| rodas em zero | −54 |
| +1 s | −62 |
| +2 s | −73 |
| +3 s em diante | −81 |

- O bit `STANDSTILL` sobe 1,10 s antes de as rodas pararem. O REQ 25 vem 0,44 s antes.
- O nosso patamar de 40 contagens a 10 por segundo reproduz isso.
- Saída: o freio vai de −81 a −41 em um frame, 0,8 s antes de as rodas girarem. O gás chega a 394 em 0,2 s, 1.066 em 0,5 s e 2.205 em 1 s.
- Saída sozinha só quando a parada durou cerca de 1 s.

## 6. Escalas e sinais

- **`STEERING_RATE`:** 0,2 confirmado (ganho 0,989, correlação 0,976, 836 mil amostras).
- **`SPEED_REAL`:** com ACC ligado, é o alvo. Painel 30 → 28, 50 → 47, 80 → 76, 100 → 96, em 99 a 100% dos frames de cada velocidade.
- **`SPEED` do painel:** 0,978 × rodas + 0,52. Marca **1 com o carro parado** (455 mil frames). O carstate não usa.
- **Portas, cinto, marcha:** porta só abre a 0 km/h; cinto 1 = solto; marcha só com os códigos esperados (P até 0 km/h, R até 5,3, D até 134).
- **Setas:** período de 0,70 s. Batem com o lado da curva em 97%.
- **`BRAKE_PRESSURE`:** máximo 3.087 (o DBC cita 4.184). Pé no freio: mediana 261. Segurando parado: cerca de 1.000.

## 7. EPS

- **`EPS_FAULT_PERMANENT` em uso:** maior sequência 0,40 s. Acima de 1 s só ao ligar o carro, parado (2,0 s). O nosso limite de 1 s não gera falso alarme andando.
- **Recusas sem mão no volante:** 73 episódios. Em 68 de 68 com histórico completo, houve repetição ou salto do contador do STEER_CMD nos 200 ms anteriores. Nenhuma só por MAC repetido.
- Rajadas com 6 ou mais quebras de contador: 70 de 1.059 derrubaram a EPS. Com 5 ou menos: 6 de cerca de 1.735.
- A partir da v13 o fork usa contador próprio: 0 recusas em 1,74 h, mesmo com 2,5% de MACs repetidos ou pulados.
- O nosso port manda um frame por frame da câmera, com contador + 1, e a câmera não perdeu contador andando. Contador próprio é reforço opcional.
- **Recuperação:** 0 de 69 voltaram com o pedido mantido. Todas voltaram depois de soltar o pedido por pelo menos 0,3 s, em 20 a 40 ms após pedir de novo. A mais longa durou 60 s.

**Erro entre comando e roda, sem mão, em graus:**

| km/h | p50 | p90 | p99 |
|---|---|---|---|
| 0–5 | 0,2 | 0,5 | 1,7 |
| 5–10 | 0,2 | 0,6 | 1,5 |
| 10–25 | 0,2 | 0,5 | 1,4 |
| 25–40 | 0,2 | 0,5 | 1,2 |
| 40–80 | 0,2 | 0,4 | 0,8 |
| 80–140 | 0,2 | 0,4 | 0,6 |

- Atraso de 100 ms, ganho de 0,994 a 1,007. A EPS segue bem o que recebe; o que falta em baixa velocidade é o comando chegar até ela.
- **Oscilação abaixo de 25 km/h:** quem a tirou foi o filtro que entrou na v2 do fork, não os limites. A 5–10 km/h, as inversões do comando caíram de 274 para 43 por minuto. O nosso port filtra em toda velocidade: não reduzir.

## 8. Longitudinal do fork

- **Paradas:** 95. Espera mediana de 16,6 s, máxima de 62 s, com REQ 13 e `BRAKE_CMD` −54 ou −55.
- **Saídas:** em 78 paradas sem freio do motorista, 64 foram iniciadas pelo openpilot e 14 com o motorista no acelerador. Do primeiro gás até a roda girar: 1,22 s.
- **O carro obedece ao openpilot com a câmera em espera:** freio e gás têm a mesma escala nos estados 2 e 3.
- **Quem recusa o freio é o módulo de freio, não a câmera.** O 0x137, byte 11, bit 5, fica em 1 enquanto ele aceita o freio do ACC. Freio pedido pelo openpilot por 0,4 s ou mais, sem o pé do motorista:

| `CRUISE_STATE_2` | Bit | Tempo | Pedido (mediana) | Medido |
|---|---|---|---|---|
| 3, ativo | 1 | 1.160 s | -0,81 | -0,81 |
| 2, disponível | 1 | 72 s | -0,74 | -0,73 |
| 4, largando | 1 | 4,3 s | -0,57 | -0,72 |
| 1, inativo | 1 | 1,8 s | -0,99 | -1,01 |
| **1, inativo** | **0** | **47,6 s** | **-0,93** | **-0,10** |

- **O bit cai uns 100 ms antes de a câmera largar o ACC,** e volta sozinho em 6 a 20 s (mediana 9,6), com ou sem pedido. A pressão volta 0,1 a 0,2 s depois dele.
- **Causa provável: contador quebrado no 0x143.** As 43 quedas do bit sem pé no freio vieram depois de 12 a 23 quebras de contador em 0,5 s, no 0x143 que o fork mandava. Só 2% das janelas têm tantas. Com o ACC original, 4.566 s andando e nenhuma queda. O nosso controlador, nos mesmos trechos: 124.290 quadros, nenhuma quebra.
- **Mandar ao carro o estado 3 com a câmera em 1 não resolve:** o fork fez isso, e o freio foi ignorado do mesmo jeito.
- **Câmera largando o ACC sozinha, andando:** 21 vezes. 16 são a recusa acima; nas outras 5 (r14--22, r15--42, r16--27, r26--10, r27--22) o bit ficou em 1 e o carro continuou freando para o openpilot (são só 1,6 s de freio pedido no estado 1). O estado foi a 1 em 19 e a 4 e depois 1 em 2; nunca a 0.
- **Sem relação com 3 m/s²:** nos 2 s antes, a aceleração medida ficou entre -3,5 e +2,2 m/s², quase sempre entre -1 e +1.
- **A câmera desistiu de segurar 5 vezes** com o carro parado, sem freio nem cancelamento do motorista, entre 7,5 e 37 s (r24--5, r28--10, r35--7, r38--1, r41--10). É a mesma recusa do módulo de freio, por 7,9 a 11,4 s. A pressão vai a zero e o carro continua parado, provavelmente pelo freio de estacionamento. Em duas o openpilot saiu normalmente, com a câmera de volta ao estado 2; em três o motorista interveio.
- **"`SPEED_REAL` = 0 aciona o freio de estacionamento":** não confirmado como causa suficiente. Em 3 de 6 paradas assim, o openpilot saiu normalmente.

**Distância e estilo, rotas r15 a r41 (190 min com o ACC do openpilot):**
- **O que o Breno usa:** 1 traço (1,25 s) em 75% do tempo; em 65%, com o estilo Standard. O nosso port não permitia essa combinação: 1 traço era Aggressive, e 2, 3 e 4 eram todos 1,45 s.
- **Espaço real com 1 traço:** mediana de 1,21 s, metade do tempo entre 0,99 e 1,40 (descontados 5 m).
- **Os traços do painel seguem os botões** em 21 de 23 cliques com o ACC da câmera ativo, e ficam guardados entre viagens. O fork conta os cliques num parâmetro próprio, que ficou diferente do painel em 20% do tempo.
- **Autospeed** (velocidade do modelo): desligado desde r27. Ligado, o modelo mandou em 56% do tempo. Desligado, o carro da frente mandou em 85%.

**Set speed no painel:**
- O valor enviado no 0x2AB (byte 22) foi igual ao do openpilot em 100% dos frames. O da própria câmera foi igual em 94,2%.
- O fork editou 75.632 de 127.586 frames do 0x2AB, com CRC certo e MAC inválido.
- **O que o painel desenha com MAC inválido não aparece em rlog.** As mensagens de commit do fork dizem que 1 traço de distância esconde o set speed e que por isso ele manda no mínimo 2. É relato, não medição.

### Curvas em estrada

81 curvas com entrada a 60 km/h ou mais e pico de pelo menos 1,5 m/s². Aceleração lateral conferida com o giroscópio (razão mediana 0,99). Em 66 delas quem controlava a velocidade era o motorista ou o ACC original; com o ACC do openpilot foram 12, todas com o autospeed desligado.

| Entrada | Curvas | Queda até o pico | Pico lateral (mediana / máximo) | Desaceleração | Pedido mínimo do modelo |
|---|---|---|---|---|---|
| 60-80 km/h | 31 | nenhuma | 2,0 / 4,3 m/s² | 0 | -0,21 m/s² |
| 80-100 km/h | 44 | 4 km/h | 2,6 / 4,1 m/s² | -0,8 m/s² | -0,34 m/s² |
| 100 km/h ou mais | 6 | 11 km/h | 2,5 / 4,0 m/s² | -1,0 m/s² | -0,36 m/s² |

As 6 mais rápidas, todas sem o ACC do openpilot:

| Antes → no pico | Pico lateral | Raio | Começou a reduzir | Desaceleração máxima |
|---|---|---|---|---|
| 131 → 112 km/h | 2,4 m/s² | 398 m | 9,8 s antes da curva | -0,8 m/s² |
| 128 → 117 km/h | 4,0 m/s² | 267 m | 3,4 s antes | -1,0 m/s² |
| 107 → 96 km/h | 2,4 m/s² | 293 m | 10 s antes | -0,7 m/s² |
| 106 → 84 km/h | 3,8 m/s² | 142 m | 2,0 s depois de entrar | -2,6 m/s² |
| 105 → 101 km/h | 2,5 m/s² | 310 m | 2,2 s depois | -1,0 m/s² |
| 101 → 90 km/h | 2,1 m/s² | 297 m | 1,4 s depois | -1,1 m/s² |

O openpilot não segura as de 3,8 e 4,0 m/s²: o limite dele é 3,0. O que o port faz nessas curvas: [notas](../docs/HAVAL_H6_NOTES.md#curva-em-estrada).

**Quem reduz melhor.** 141 curvas com entrada a 40 km/h ou mais, sem seta. Confortável = 2,5 m/s² no ponto mais fechado, já com a inclinação da pista. Em 46 a entrada estava pelo menos 3 km/h acima disso (precisavam reduzir); em 95, não. "Começou" = pelo menos 0,5 s abaixo de -0,3 m/s². Medianas:

| | Começou, das 46 | Segundos antes | Faltou reduzir | Reduziu a mais | Reduziu nas 95 que não precisavam |
|---|---|---|---|---|---|
| Só o modelo | 31 | 5,8 | 4,8 km/h | 0 | 31 |
| Modelo + regra da comma | 34 | 5,0 | 3,5 km/h | 0 | 31 |
| SCC-V | 43 | 5,6 | 0 | 0,6 km/h | 70 |
| **Modelo + a nossa regra (até -1,2 m/s²)** | **43** | **6,0** | **0,3 km/h** | **0** | **40** |

O que o carro fez de verdade, sem carro à frente:

| | Precisavam | Segundos antes | Faltou reduzir | Não precisavam | Reduziu nelas | Quanto a mais |
|---|---|---|---|---|---|---|
| ACC original | 6 | 4,0 | 7,8 km/h | 15 | 10 | 4,6 km/h |
| Motorista | 12 | 6,4 | 3,2 km/h | 18 | 4 | 7,1 km/h |

O ACC original chega tarde nas fechadas e reduz sem precisar nas abertas. São poucas curvas. Freada máxima dele nessas 21: mediana -0,8 m/s², 10% delas abaixo de -1,8, a pior -2,6. Com a nossa regra, nas mesmas 21: -0,5, -1,2 e -1,2.

Limite da simulação: as lógicas andam pela pista gravada, a partir da velocidade de entrada, com 0,25 s de atraso. O pedido do modelo é o gravado, feito para a velocidade que o carro tinha ali, e os modelos dos logs são mais antigos que o deste branch.

### Aceleração lateral e soltura

A pergunta era se o carro solta a direção perto de 3 m/s² laterais.

- **ACC da câmera:** em 14 trechos com pico de 3 m/s² ou mais, caiu sozinho 1 vez (r16--27, ACC original, pico de 3,27, 0,9 s depois do pico) e em 2 o motorista freou. Nos outros 11 ficou ligado, com picos de até 4,26. Não há um limite fixo em 3.
- **Direção:** 75 recusas da EPS, 65 delas abaixo de 0,5 m/s². Por minuto não aumentam com a curva. O openpilot nunca esterçou acima de 3: o limite dele é esse.
- **Direção da própria câmera:** só 12 s de uso nos logs, tudo abaixo de 1 m/s². Não dá para dizer quando ela solta.
- **Para o port:** a direção do openpilot não depende do ACC da câmera. Em r16--27 a câmera saiu e a EPS continuou atendendo o openpilot.

### Distância do ACC original

O 0x2AB traz a distância até o carro da frente: 12 bits a partir do bit mais alto do byte 37, em 1/16 m. Correlação de 0,97 com a visão.

| ACC original, velocidade constante | 20 km/h | 40 km/h | 60 km/h | Parado |
|---|---|---|---|---|
| 1 traço | 15,0 m | 20,5 m | 30,5 m | 3,0 m (22 paradas) |
| 2 traços | 13,5 m (só 5 s) | 23,0 m | 34,0 m | sem dado |

- Base: 35, 54 e 51 s com 1 traço; 5, 23 e 24 s com 2. Com 3 e 4 traços o ACC original nunca foi usado.
- A 60 km/h, o nosso 1 traço fica a 26 m e o 3 a 34 m. Parado, ficamos a uns 5 m.

### Carro da frente saindo da faixa

A pergunta era se o openpilot larga cedo o carro que está saindo e acelera em cima dele. **Sim.** Para saber quando o carro saiu de verdade, serviu a distância do ACC original (acima): ela aparece em 97 a 99% do tempo em que a câmera vê um carro. 6,4 h andando atrás de alguém, até 50 m, sem seta nem troca nossa.

| A câmera largou e o ACC original ainda via o carro | Vezes | Por mais quanto tempo (mediana / 90% / máx) |
|---|---|---|
| Ele saiu mesmo | 123 | 0,95 / 2,05 / 6,7 s |
| A câmera voltou a ver o mesmo carro | 86 | 0,95 / 2,95 / 5,5 s |

- **Onde ele estava:** só 0,4 a 1,3 m fora do centro. Para sair inteiro precisa de uns 2,6 m. A câmera some com ele ou escorrega para o próximo: numa vez, a 41 km/h, a distância foi de 8 a 44 m em 1 s e o carro acelerou até 49 km/h.
- **A posição lateral não serve de gatilho:** no instante da largada ela não diz quanto falta para ele sair (correlação de -0,08). Por isso a regra usa tempo.
- **O que o carro do Breno fez,** com o fork dele no acelerador: das 74 largadas, em 16 acelerou e depois passou de -1 m/s² freando; em 3, de -2.

**O nosso planejador, em simulação,** nas 288 largadas (117 saíram depois, 82 voltaram, 89 já tinham saído), com a velocidade escolhida 29 km/h acima. Conta quem passou de 0,3 m/s² e, nos 5 s seguintes, freou além do valor:

| Autospeed desligado | Pico de aceleração (mediana / 90%) | Além de -1 | Além de -2 | Além de -3 |
|---|---|---|---|---|
| Aggressive, antes → agora | 2,0 / 2,0 → 0,6 / 1,7 | 54 → 39 | 28 → 18 | 16 → 8 |
| Standard | 1,8 / 2,0 → 0,4 / 1,2 | 50 → 29 | 21 → 8 | 9 → 0 |
| Relaxed | 1,6 / 2,0 → 0,2 / 1,0 | 46 → 22 | 20 → 6 | 7 → 0 |

| Autospeed ligado | Pico de aceleração (mediana / 90%) | Além de -1 | Além de -2 | Além de -3 |
|---|---|---|---|---|
| Aggressive, antes → agora | 0,2 / 1,1 → 0,2 / 1,0 | 12 → 10 | 4 → 3 | 1 → 0 |
| Standard | 0,2 / 1,0 → 0,1 / 0,8 | 9 → 6 | 4 → 1 | 1 → 0 |
| Relaxed | 0,2 / 0,8 → 0 / 0,6 | 8 → 4 | 4 → 0 | 0 → 0 |

**Falsos positivos,** em todos os logs, em janelas de 10 s (7,4 h acima de 11 km/h, Standard, autospeed desligado): 89 esperas por hora, 54 delas seguraram o acelerador por mais de 0,2 s, no total 2,6% do tempo. Nenhuma janela teve freada pior que antes e 15 tiveram melhor. Em curva, com o carro seguido fora da nossa faixa: 31 vezes, só acelerando mais tarde.

**O que não valeu a pena:**

- **Usar a distância do ACC original para saber quando ele saiu:** mesma contagem de freadas.
- **Manter o carro largado como se ainda estivesse ali:** freou a mais em 74 das 288 vezes.

Limite da simulação: o carro da frente faz o que fez no log, sem reagir ao nosso, e os modelos dos logs são mais antigos que o deste branch.

### Aggressive mais forte

O [reforço](../docs/HAVAL_H6_NOTES.md#o-quanto-cada-estilo-acelera) proporcional do Aggressive foi de 20% para 40%, com subida limitada a 0,5 m/s³. Tudo em simulação com o nosso planejador e o autospeed ligado.

**Aceleração média pedida, estrada livre.** O modelo pede o que pediu nos logs em cada faixa: o percentil 90 (arrancada normal) e o 99 (as mais fortes).

| km/h | 0-18 | 18-36 | 36-54 | 54-72 | 72-90 | 90-100 | 0 a 100 |
|---|---|---|---|---|---|---|---|
| Normal, antes → agora | 1,27 → 1,39 | 1,45 → 1,64 | 1,11 → 1,25 | 0,86 → 0,96 | 0,72 → 0,79 | 0,63 → 0,69 | 29,0 → 26,3 s |
| Mais fortes | 1,61 → 1,61 | 2,00 → 2,00 | 1,87 → 1,99 | 1,46 → 1,65 | 1,15 → 1,29 | 0,85 → 0,95 | 19,3 → 18,0 s |

Standard faz 37,3 e 22,7 s; Relaxed, 53,2 e 28,7 s. Com o autospeed desligado são 14,5 s em qualquer estilo.

**Em malha fechada sobre os logs** (288 largadas do carro da frente e 2.457 janelas de 10 s, 7,4 h):

| Aggressive | Antes | Agora |
|---|---|---|
| Largadas: acelerou e depois freou além de -1 / -2 / -3 m/s² | 10 / 3 / 0 | 10 / 3 / 0 |
| Janelas com freada além de -1 / -2 / -3 m/s² | 580 / 108 / 13 | 583 / 109 / 16 |
| Subidas de aceleração acima de 1,5 / 2 / 3 m/s³, por hora | 22,4 / 4,5 / 1,5 | 26,0 / 4,7 / 1,5 |
| Velocidade no ponto mais fechado da curva | | +0,07 km/h em média, +2,1 no pior caso |

- Uma das 2.457 janelas passou a frear mais de 0,3 m/s² mais forte.
- Standard e Relaxed: 2.060 cenas cada, nenhuma diferença.
- **Ao engatar ou soltar o pedal já acelerando,** o Aggressive agora começa mais suave que antes, por uns 0,5 s, e passa à frente em seguida.
- **O que não valeu a pena:** subir a parte fixa. Com 0,4 e 30% o ganho é parecido, mas mais freadas leves do modelo viram aceleração (de 1,3% para 1,7% do tempo).

### Ponto cego (0x16F)

O radar traseiro informa os dois lados no byte 10. 762 de 764 segmentos, 12,5 h:

| Bit do byte 10 | Significado |
|---|---|
| 4 e 5 | carro à esquerda; alerta, com a seta desse lado |
| 2 e 3 | carro à direita; alerta, com a seta desse lado |
| 1 | alerta de qualquer lado |

| | Esquerda | Direita |
|---|---|---|
| Acendeu | 911 vezes | 1.174 vezes |
| Com o alerta (valor 3, `car_present_blinker_active`) | 41 | 58 |
| Duração mediana | 3,1 s | 3,2 s |
| Tempo aceso, 32 a 60 km/h / acima de 60 | 9,6% / 1,4% | 15,2% / 2,5% |

- O alerta só aparece com a seta daquele lado. De 1 a 10 km/h, nenhum lado acende.
- **Erro corrigido:** `BSM_RIGHT` incluía o bit 1. Com carro e seta à esquerda, acusava também um carro à direita: 75 s nos logs.
- **Trocas de faixa do openpilot:** 34. Nenhuma começou com a luz do destino acesa. Em 3 ela acendeu depois, aos 0,3, 0,3 e 4,8 s, e o openpilot seguiu; em outras 5, só o outro lado acendeu.
- **Trocas interrompidas:** em 4 a direção foi desligada no meio, e o modelo ainda queria trocar (probabilidade de 0,66 a 1,0). Ele guarda o pedido por 6,6 s, por isso agora a memória é apagada.
- **O radar não antecipa:** os campos de alvo só têm valor com a luz já acesa.
- **Não dá para conferir:** a luz do retrovisor. Não há vídeo nem outra mensagem com ela.

### O que o panda passou a conferir

- **Mão no volante (0x147):** em 4,2 h com o fork esterçando, o torque passou de 1,7 Nm 529 vezes e de 2,2 Nm 63 vezes, nunca por mais de 2 leituras seguidas (40 ms), porque o fork soltou. O panda só bloqueia com 6 leituras acima de 2,2 Nm para o mesmo lado: nenhuma vez aqui. Em toda a condução, isso aconteceu 7 vezes, todas com a direção solta.
- **Estados do 0x143:** com pedido 12, 13 ou 25, a câmera só usou dois pares: `0x80000`/`0x1FFFE` (tração) e `0`/`0x1FFFC` (regeneração), em 859 mil frames.
- **Velocidade do painel (0x103), não usada:** ficou a menos de 2 m/s da média das rodas em todos os 2,26 M de frames, menos um. Parado, marca 1 km/h. Entre 90 e 126 km/h, 0,46 m/s abaixo das rodas (mediana).

## 9. PHEV19 × PHEV35: conferir com rotas do PHEV35

1. **Identificação:** comparar com os dois fingerprints, em várias partidas: o conjunto muda de um PHEV19 para outro e, no mesmo carro, entre partidas.
2. **CRCs:** rodar a mesma checagem nos blocos que o panda valida (0xA1, 0x13B, 0xC7, 0xB5). Um xor diferente impede o engate.
3. **Freio:** 0x120 com só dois conteúdos e 0xB5 byte 27 bit 0 acompanhando em até 30 ms.
4. **Força:** escala do freio, gás por velocidade, −81 na espera e tempo até a roda girar. Motorização e massa diferentes.
5. **EPS e sinais:** recusa por contador, recuperação após 0,3 s, `RATE_DIRECTION` 0/1 ou 0/3, `SPEED_REAL` como alvo, `CRUISE_STATE_2 = 2` na espera.

## O que estes logs não respondem

- **AEB em força total:** nenhum acionamento em 12,5 h. **É o risco mais importante em aberto.** O que se sabe:
  - Os alertas de colisão da câmera vão pelo **0x18B**, que o port nunca bloqueia nem edita: 40 episódios, 23 deles a menos de 3 s da colisão.
  - Em r36--5, com o ACC do openpilot ligado e o 0x143 da câmera ocioso, a pressão do freio subiu 40 ms depois do 0x18B e antes do pedal. É um caso só, de freada parcial.
  - No 0x143 não aparece bit de AEB, e o pedido da câmera nunca passou de -138. Com alpha longitudinal ligado, o port zera esse pedido; desligado, a mensagem passa intacta (613.045 frames conferidos).
  - Repassar o 0x143 original não é seguro: depois do freio, a câmera ainda pedia gás em 74 de 140 casos.
- **O nosso código dirigindo:** o replay prova leitura, segurança e formato das mensagens. Não prova conforto nem estabilidade em malha fechada.
- **O que o motorista vê no painel,** por exemplo quando a câmera larga o ACC e o openpilot continua.
- **Identificação por FW:** a consulta nunca foi feita.
- **Qualquer coisa sobre o PHEV35.**
