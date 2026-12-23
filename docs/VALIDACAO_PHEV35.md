# Validação do PHEV35 — roteiro por etapas

O port foi feito e testado no PHEV19 2026/27 (carros do Marco, do Breno e do nGoline). **O PHEV35 nunca rodou este código.** Só passe para a etapa seguinte quando todos os critérios de saída estiverem cumpridos.

Vale em todas as etapas: freio ou toque para cima na alavanca desliga direção e ACC. Se um dos dois falhar uma única vez, pare e volte para a etapa 1.

## Como forçar só dashcam (sem atuar)

Faça isto logo depois de instalar, **antes de ligar o carro**: a instalação vem com o openpilot habilitado.

- Na tela do comma four: Settings → driving → **enable openpilot** desligado. No comma 3X: Settings → Toggles → **Enable openpilot** desligado.
- Por SSH, em `/data/openpilot`: `python3 -c "from openpilot.common.params import Params; Params().put_bool('OpenpilotEnabledToggle', False)"`.
- O ajuste persiste depois de reiniciar. Com o carro ligado, a mudança reinicia o openpilot.
- Para conferir no rlog: `carParams.passive = true` e `pandaStates.safetyModel = noOutput`. Nesse modo o panda não envia nada e o carro fica original.

Há também uma trava automática: sem as mensagens 0xB5 e 0xC7, que só o MK4 tem, o port entra sozinho em dashcam.

## Etapa 0 — Chicote e conectores (carro desligado)

1. Compare o conector da câmera do PHEV35 com o do chicote: formato, trava, número e posição dos pinos.
2. Fotografe os dois lados antes de desmontar.
3. Ligue o carro com o chicote instalado e o comma **desconectado**.

- **Critério de saída:** encaixe sem força, nenhum aviso novo no painel, ACC e assistente de faixa originais funcionando em um trajeto curto.
- **Abortar se:** o conector for diferente ou aparecer aviso de câmera, ADAS, direção ou airbag. Volte ao original e não adapte pinos.

## Etapa 1 — Só dashcam (alguns dias)

1. Deixe o openpilot desligado como descrito acima e dirija normalmente, usando o ACC e a faixa originais.
2. Grave FW, fingerprint e rotas conforme [HAVAL_H6_NOTES.md](HAVAL_H6_NOTES.md#como-capturar-do-phev35).
3. Em cada partida, espere uns 30 s parado antes de sair.

- **Critério de saída:**
  - `canValid` o tempo todo e nenhum aviso novo no painel;
  - 0xB5, 0xC7 e os IDs de controle presentes, com o mesmo tamanho do PHEV19;
  - velocidade, ângulo (sinal e escala), torque do motorista, freio, acelerador, marcha, portas, cinto, setas e ponto cego batendo com o que aconteceu no carro;
  - alavanca com os cinco códigos conhecidos (0x0F, 0x4B, 0x5A, 0x2D, 0x3C);
  - fingerprint e FW do PHEV35 salvos, calibração concluída.
- **Abortar se:** qualquer sinal divergir, principalmente freio, alavanca ou ângulo. Corrija o DBC antes de seguir.

## Etapa 2 — Só direção, com o ACC original

Reta, dia, pista seca, sem trânsito perto. Ligue **enable openpilot** e deixe **alpha longitudinal** desligado (Settings → developer). O openpilot só esterça e o ACC continua sendo o do carro. Essa combinação ainda não foi testada em nenhum MK4, então comece em um local fechado a 20-30 km/h.

1. Engate com a alavanca até o fim e, com as mãos no volante, pise no **freio**. Repita 10 vezes.
2. Repita 10 vezes com um **toque leve para cima** e 10 com o toque até o fim.
3. Segure o volante contra o comando: ele tem de ceder sem esforço.
4. Tente engatar com o freio pressionado: nada pode ligar.
5. Só depois vá para uma reta a 60-80 km/h e, por último, curvas abertas.

- **Critério de saída:** 30 de 30 desligamentos imediatos. No rlog, `pandaStates.controlsAllowed` cai no mesmo instante do freio e o `STEER_CMD` volta para 0x1F/0x81. Sem oscilação do volante, sem recusa do EPS e sem alarme no painel.
- **Abortar se:** um desligamento falhar, o volante oscilar ou puxar, aparecer "controls mismatch", falha de direção, ou o carro sair da faixa.

## Etapa 3 — ACC do openpilot

Ligue **alpha longitudinal**. O próprio openpilot avisa que isso pode desligar a frenagem automática de emergência (AEB) do carro, então conte só com o seu pé. Trânsito leve, distância grande, pé pronto para o freio.

1. Primeiro, sem carro à frente: manter 40, 60 e 80 km/h, subir e descer a velocidade setada.
2. Depois, seguir um carro em velocidade constante e em reduções suaves.
3. Repita os testes de freio e de toque para cima da etapa 2, agora também durante aceleração e frenagem do ACC.
4. **Para e anda só no fim**, e só depois de portar e revisar a parada e a arrancada (ver [pendencias/ideias.md](../pendencias/ideias.md)).

- **Critério de saída:** acelerações e frenagens previsíveis, sem trancos entre gás, regeneração e freio. Velocidade real perto da pedida. Nenhum "Cruise Fault". No para e anda: 20 paradas sem avançar, sem freio de estacionamento inesperado e com arrancada suave.
- **Abortar se:** o carro acelerar sem pedido, frear forte sem motivo, demorar a frear atrás de outro carro ou acusar falha do ACC. A resposta do PHEV35 pode diferir da do PHEV19: ajuste com as rotas dele, não no chute.

## Etapa 4 — Viagem

Rodovia, de dia, com paradas a cada hora para anotar o que aconteceu.

- **Critério de saída:** duas viagens de 1 h ou mais sem desengate inesperado, sem alerta de falha e sem necessidade de corrigir a direção.
- **Abortar se:** houver qualquer evento das etapas anteriores, chuva forte, obra ou faixa apagada.

## Registro

| Etapa | Data | Rotas (`dongle/rota`) | Commit instalado | Resultado |
|---|---|---|---|---|
| 0 | | | | |
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |
| 4 | | | | |
