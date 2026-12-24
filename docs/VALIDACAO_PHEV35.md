# Validação do PHEV35: roteiro por etapas

**O PHEV35 nunca rodou este código.** O que muda em relação ao PHEV19 está nas [notas](HAVAL_H6_NOTES.md#phev19-onde-o-port-foi-feito--phev35-o-carro-do-gustavo).

## Regras de todas as etapas

- Só passe adiante com **todos** os critérios de saída cumpridos.
- Mãos no volante e pé perto do freio. Engatado, o aviso de mãos fora do painel fica escondido.
- Freio ou toque para cima na alavanca desliga direção e ACC. **Se um dos dois falhar uma única vez, o teste acabou.**
- **Como parar:** pise no freio, assuma o volante, encoste em local seguro, desligue **enable openpilot** e anote a hora. Volte para a etapa 1 e só avance de novo com a causa encontrada nos logs.

## Só dashcam (sem atuar)

- **Na tela do comma four:** Settings → driving → **enable openpilot** desligado. No comma 3X: Settings → Toggles → **Enable openpilot**.
- **Por SSH, em `/data/openpilot`:** `python3 -c "from openpilot.common.params import Params; Params().put_bool('OpenpilotEnabledToggle', False, block=True)"`.
- **Para conferir no rlog:** `carParams.passive = true` e `pandaStates.safetyModel = noOutput`. Assim o panda não envia nada e o carro fica original.

O ajuste continua valendo depois de reiniciar. O port entra sozinho em dashcam se faltarem 0xB5 e 0xC7, mas não conte com isso: o PHEV35 pode ter as duas.

## Etapa 0: chicote, sem o comma

1. Com o carro desligado, fotografe o conector da câmera antes de desmontar e compare com o do chicote: formato, trava, número e posição dos pinos.
2. Ainda desligado, instale o chicote. Depois ligue o carro **sem o comma**.
3. Dirija um trajeto curto com o ACC e o assistente de faixa originais.

- **Critério de saída:** encaixe sem força, nenhum aviso novo no painel, ACC e assistente de faixa funcionando.
- **Pare se:** o conector for diferente ou aparecer aviso de câmera, assistência, direção ou airbag. Volte ao original e não adapte pinos.

## Etapa 1: só dashcam (alguns dias)

1. [Instale a branch](HAVAL_H6_NOTES.md#instalar-no-comma-four) e, **antes de ligar o carro**, desligue **enable openpilot** como acima.
2. Ligue o carro e confira no primeiro rlog que está em dashcam.
3. Dirija normalmente com o ACC e a faixa originais. Em cada partida, espere uns 30 s parado antes de sair.
4. Grave firmware, fingerprint e rotas conforme as [notas](HAVAL_H6_NOTES.md#como-capturar-do-phev35).
5. Se a tela disser que o carro não foi reconhecido, é o esperado: a plataforma não é forçada e o fingerprint do PHEV35 ainda não existe. O openpilot grava o CAN e não atua. Acrescente o fingerprint tirado dessas rotas, instale de novo e repita os itens 2 a 4 com o carro reconhecido.
6. Compare as rotas com a tabela abaixo.

Valores do PHEV19, dos [logs do Breno](../pendencias/logs-breno-phev19.md):

| O quê | PHEV19 | Se o PHEV35 for diferente |
|---|---|---|
| CRC (xor) de 0xA1, 0xC7, 0xB5 bytes 24-31 e 0x13B bytes 0-7 e 40-47 | 2D, 22, FB, 7F, 1A | o openpilot não engata |
| Contadores | 0 a 14; no 0x13B, os dos bytes 7 e 47 sempre iguais | o openpilot não engata |
| Freio: 0x120 e 0xB5 byte 27 bit 0 | mudam juntos, em até 30 ms | não passe da etapa 1 |
| Câmera sem frear e sem acelerar (0x143) | `BRAKE_CMD` -41 e `GAS_CMD` 0 | rever o freio e o gás antes da etapa 3 |
| ACC original segurando o carro parado | `BRAKE_CMD` até -81, `BRAKE_OR_GAS_REQ` 25, `CRUISE_STATE_2` 2 na maior parte do tempo | rever a parada antes da etapa 3 |

- **Critério de saída:**
  - `canValid` o tempo todo e nenhum aviso novo no painel;
  - 0xB5, 0xC7 e os outros IDs de controle presentes, com o mesmo tamanho do PHEV19;
  - velocidade, ângulo (sinal e escala), torque do motorista, freio, acelerador, marcha, portas, cinto, setas e ponto cego batendo com o que aconteceu;
  - alavanca com os cinco códigos conhecidos (0x0F, 0x4B, 0x5A, 0x2D, 0x3C);
  - carro reconhecido em todas as partidas, sem forçar a plataforma; firmware e fingerprint salvos; calibração concluída.
- **Pare se:** qualquer sinal divergir, principalmente freio, alavanca ou ângulo. Corrija antes de seguir.

## Etapa 2: só direção, com o ACC original

Ligue **enable openpilot** e deixe **alpha longitudinal** desligado (Settings → developer). Essa combinação nunca foi testada em nenhum MK4. O carro também vê o gesto na alavanca, então o ACC original liga junto. Quando o openpilot desliga, o ACC original tem de desligar também.

Local fechado, reta, dia, pista seca, 20-30 km/h:

1. Com o freio pressionado, puxe a alavanca até o fim, 10 vezes: nada pode ligar.
2. Engate, mãos no volante, e pise no **freio**. 10 vezes.
3. Engate e dê um **toque leve para cima**. 10 vezes. Depois, 10 com o toque até o fim.
4. Atrás de um carro parado, deixe o ACC original segurar o carro e dê um **toque leve para cima**: o ACC tem de apagar no painel. Esteja com o pé no freio.
5. Engate e gire o volante contra o comando: ele tem de ceder. O openpilot continua engatado e volta a esterçar sozinho quando o volante estiver a menos de 30° do centro.

Só com tudo certo: reta a 60-80 km/h sem trânsito perto e, por último, curvas abertas.

**Ponto cego**, com outro carro combinado na faixa ao lado, a 60 km/h ou mais, mãos no volante:

1. Com a luz acesa, ligue a seta e dê o toque: a troca não pode começar. Dos dois lados.
2. Comece a troca com a faixa livre e o outro carro bem atrás. Quando a luz acender, tem de aparecer "Lane Change Canceled", com som, e o carro tem de voltar. **Assuma se ele não voltar.** [Depois da linha ele não volta](HAVAL_H6_NOTES.md#troca-de-faixa-e-ponto-cego).
3. Troque para um lado com um carro só do outro: a troca tem de seguir normal.

- **Critério de saída:** 30 de 30 desligamentos imediatos. No rlog, `pandaStates.controlsAllowed` cai no instante do freio e o `STEER_CMD` volta para 0x1F/0x81. Sem oscilação do volante, sem recusa do EPS e sem alarme no painel.
- **Pare se:** um desligamento falhar, o ACC original continuar ligado depois do openpilot, algo ligar com o freio pressionado, o volante oscilar, puxar ou não ceder, aparecer "Controls Mismatch" ou falha de direção, ou o carro sair da faixa.

## Etapa 3: ACC do openpilot

Ligue **alpha longitudinal**. O próprio openpilot avisa que isso pode desligar a frenagem automática de emergência (AEB) do carro, e o panda limita a força do freio: em emergência, conte só com o seu pé.

- Ele **para sozinho em sinal vermelho, sai no verde e reduz antes da curva**. A [redução em curva](HAVAL_H6_NOTES.md#curva-em-estrada) nunca rodou num carro: vá com o pé pronto. Nos itens 1 a 3, escolha trechos sem semáforo.
- Faça a etapa inteira com o **autospeed ligado**, como vem. Desligado, ele [não para no sinal nem reduz em curva](HAVAL_H6_NOTES.md#autospeed): só teste depois, com o pé pronto para frear.
- "Take Control of the Pedals": o carro parou de aceitar o freio do openpilot. **Freie você.** Anote a hora.
- Se o ícone do ACC sumir do painel do carro e a tela do comma continuar engatada, é a câmera que largou o ACC dela: o openpilot segue. Confira que ele ainda freia, com o pé pronto, e anote a hora.

1. No local da etapa 2, repita os testes de freio e de toque para cima, agora também com o ACC acelerando e freando.
2. Sem carro à frente: manter 40, 60 e 80 km/h, subir e descer a velocidade. O painel tem de mostrar a mesma velocidade da tela do comma.
3. Trânsito leve, com 4 traços de distância: seguir um carro em velocidade constante e em reduções suaves. Se ele for parar, assuma. Depois passe por 3, 2 e 1 traço: o espaço tem de diminuir a cada um.
4. **Carro da frente saindo da faixa**, com um carro combinado, a 60 km/h e em cada estilo (**driving personality**): ele troca de faixa e o seu só pode acelerar [depois da espera](HAVAL_H6_NOTES.md#carro-da-frente-saindo-da-faixa). Repita com ele voltando no meio: o seu tem de seguir atrás, sem arrancar nem frear forte. Pé pronto para frear.
5. **Para e anda só no fim**, depois da revisão de parada e arrancada (ver [pendências](../pendencias/ideias.md)).

- **Critério de saída:** acelerações e frenagens previsíveis, sem trancos entre gás, regeneração e freio, velocidade real perto da pedida, nenhum "Take Control of the Pedals" nem "Cruise Fault". No para e anda: 20 paradas sem avançar, sem freio de estacionamento inesperado e com arrancada suave.
- **Pare se:** o carro acelerar sem pedido, frear forte sem motivo, demorar a frear atrás de outro ou acusar falha do ACC. Ajuste com as rotas do PHEV35, não no chute.

## Etapa 3b: modo Flex (opcional)

Faça as etapas 2 e 3 inteiras no **Padrão** antes. Depois troque para **Flex** ([onde fica](HAVAL_H6_NOTES.md#ligar-e-desligar)) e volte ao local da etapa 2:

1. Com o freio pressionado, faça cada gesto da tabela das notas, 5 vezes: nada pode ligar.
2. Toque leve: só a direção liga. Pise no **freio**: ela tem de soltar. 10 vezes. Repita com o toque para cima.
3. Um puxão até o fim: só o ACC liga, o volante é seu. Pise no freio. 10 vezes.
4. Dois puxões em 1 s: os dois ligam. Freio e toque para cima, 10 vezes cada.
5. Com o carro parado pelo ACC, atrás de outro, dê um toque leve: o freio **não** pode soltar. Pé pronto para frear. 5 vezes.

- **Critério de saída:** cada gesto liga só o que a tabela diz, e freio e toque para cima desligam tudo em 100% das vezes.
- **Pare se:** a direção continuar ativa depois do freio, ou ligar algo diferente do gesto. Volte para o Padrão.

## Etapa 4: viagem

Rodovia, de dia, tempo bom, com parada a cada hora para anotar o que aconteceu.

1. Comece a 80 km/h. Suba para 100 e depois para 110-120 só depois de uma viagem sem problema em cada velocidade.
2. **Curvas, até 100 km/h:** ele deve começar a reduzir uns 6 s antes, de leve. Se faltarem 3 s e ele não tiver começado, reduza você e anote a hora. **A 110-120 km/h, reduza você nas fechadas:** a freada dele é leve e pode não bastar. Se aparecer "Slow Down, Sharp Curve Ahead", freie e anote a hora.
3. Guarde as rotas com o **autospeed ligado** acima de 100 km/h: são as que faltam para conferir a [redução em curva](../pendencias/ideias.md#código).

- **Critério de saída:** duas viagens de 1 h ou mais sem desengate inesperado, sem alerta de falha e sem precisar corrigir a direção.
- **Pare se:** acontecer qualquer evento das etapas anteriores. Dirija sem o openpilot em chuva forte, obra ou faixa apagada.

## Registro

| Etapa | Data | Rotas (`dongle/rota`) | Commit instalado | Resultado |
|---|---|---|---|---|
| 0 | | | | |
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |
| 3b | | | | |
| 4 | | | | |
