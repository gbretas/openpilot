# Pendências do port: Haval H6 PHEV35

Ideias futuras ficam no [ROADMAP](../ROADMAP.md).

## Precisa do PHEV35

- [ ] **Validar no carro** seguindo [VALIDACAO_PHEV35.md](../docs/VALIDACAO_PHEV35.md).
- [ ] **Medir o que está pendente** na [tabela PHEV19 × PHEV35](../docs/HAVAL_H6_NOTES.md#phev19-onde-o-port-foi-feito--phev35-o-carro-do-gustavo).
- [ ] **Fingerprint do PHEV35.** Se o carro não for reconhecido, acrescentar o fingerprint tirado das rotas dele, com várias partidas a frio. Ver também se ele responde à consulta de firmware: o carro do Marco não respondeu, e nos logs do Breno a consulta nunca foi feita.
- [ ] **Rota de teste.** O MK4 não tem rota pública em `opendbc/car/tests/routes.py`. Subir uma do PHEV35 e fazer o `test_models.py` passar nela. O teste de transmissão dele monta mensagens sem o quadro da câmera, e o MK4 só transmite em resposta a ela: vai precisar de ajuste.

## Precisa de logs do MK4

Os do Breno já responderam CRC, contadores, frequências, escalas e a recusa da EPS: [resumo](logs-breno-phev19.md). Falta:

- [ ] **AEB em força total.** Nunca gravado. Os alertas saem pelo 0x18B, que o port não toca; falta provar que a frenagem não depende do 0x143, que não passa com alpha longitudinal ligado. Até lá, o longitudinal fica experimental.
  1. Em toda rota nova, procurar 0x18B diferente de `00 80 12 00 00 00` (bytes 9 a 14) com pressão de freio e sem pedal.
  2. Se for testar de propósito: **enable openpilot** desligado, área fechada, alvo leve de espuma ou inflável, 20 km/h, rota de fuga e pé no freio. 3 passagens.
  3. Se o 0x143 da câmera continuar ocioso na frenagem, o AEB não depende dele. Se mudar, achar o bit antes de repassar qualquer coisa: a câmera ainda pede gás por até 80 ms depois do freio.
- [ ] **Freio do ACC recusado no PHEV35.** No PHEV19 o 0x137 (byte 11, bit 5) avisa, e só depois de contador quebrado ([números](logs-breno-phev19.md#8-longitudinal-do-fork)). No PHEV35, conferir que o bit fica em 1 com o ACC original freando e contar os avisos "Take Control of the Pedals". Se o bit nunca for 1, o port não avisa.
- [ ] **Gás no PHEV35.** Basta log com o ACC original: 3 rotas de 10 min, a 30, 60 e 100 km/h, subindo a velocidade de 10 em 10. Se der entre 0,55 e 0,80 m/s² por 1000 contagens, manter `MK4_GAS_MAX` em 3000; fora disso, usar 2000 dividido por esse valor.
- [ ] **CRC depois de atualização.** Repetir a conferência em todo carro novo: um CRC diferente impede o engate.
- [ ] **Sinais sem uso no port.** Auto hold e freio de estacionamento.

Rotas para estudo:

- MK3, públicas: `756ee253ae4159bc/0000000f--e351b12a40`, `756ee253ae4159bc/0000000d--7104b6ebf0`, `075b133b6181e058/00000163--443c7a62d5`.
- MK4: os rlogs do Breno (fora do repositório). Pedir também ao Marco.

## Código

- [ ] **Parada e arrancada.** Já seguem o ACC original e a `gwm-v1.0` do nGoline nos logs. Falta validar no carro: parada, espera, saída e subida.
- [ ] **Direção abaixo de 30 km/h: teste A/B.** Os logs não sustentam mudar os limites. No carro, comparar o atual com `MK4_ANGLE_RATE_LOW` 1,0 e `MK4_ANGLE_ERROR_MAX` 6,0: as mesmas 4 curvas fechadas, 10 passagens com cada um. O panda aceita os dois sem mudança. Não mexer no filtro.
- [ ] **Gás de cruzeiro em alta.** 192 contagens seguram uns 40 km/h; a 100 km/h são cerca de 400. O integrador cobre a diferença. Só mexer se o carro perder velocidade em alta.
- [ ] **Redução em curva: conferir no carro.** A [regra nova](../docs/HAVAL_H6_NOTES.md#curva-em-estrada) só foi medida nos logs e em simulação. Gravar rotas do PHEV35 acima de 80 km/h com o autospeed ligado e conferir quando começa, se sobra ou falta e se freia em reta.
  - **SCC-V** (ramo `mk4-sccv-curve-brake` do repositório do Breno, escrito pelo Marco sobre o sunnypilot): comparado nas mesmas curvas, começa quase junto (5,6 s antes, contra 6,0), mas reduz também em 70 das 95 curvas que não precisavam (a nossa, 40) e freia 6,2 s à toa em 51,6 min de reta (a nossa, 1,5). Não veio.
  - **Falta:** mais folga em curva fechada acima de 100 km/h, que o modelo vê tarde. A freada para em -1,2 m/s² para não passar da do ACC original. Mapa resolveria; hoje não há no port.
- [ ] **Ponto cego durante a troca de faixa: conferir no carro.** O [cancelamento](../docs/HAVAL_H6_NOTES.md#troca-de-faixa-e-ponto-cego) só rodou em simulação. No MK3, o `BSM_RIGHT` tem a mesma posição de bits que estava errada no MK4: conferir com logs de MK3 antes de mudar.
- [ ] **Carro da frente saindo da faixa: conferir no carro.** A [espera](../docs/HAVAL_H6_NOTES.md#carro-da-frente-saindo-da-faixa) só foi medida nos logs e em simulação. Conferir se 1,0, 1,5 e 2,5 s parecem naturais. Se incomodar em curva, soltar na hora quando o carro seguido for da faixa ao lado.
- [ ] **Aggressive mais forte: conferir no carro.** O [reforço de 40%](../docs/HAVAL_H6_NOTES.md#o-quanto-cada-estilo-acelera) só foi medido nos logs do PHEV19 e em simulação. No PHEV35, ver se a retomada agrada e se o carro não entrega mais do que o pedido.
- [ ] **"Initial Max Speed" não faz nada no MK4.** O ajuste do openpilot aparece nas telas, mas a velocidade inicial segue a do carro. Esconder ou usar.
- [ ] **Flex, detalhes de baixa prioridade.** (a) Engatar o ACC com o pé no acelerador só mostra o ícone no painel depois de soltar o pedal. (b) Se um frame da alavanca se perder entre o panda e o openpilot durante um toque leve, o openpilot segue com o ACC e o panda não deixa mais acelerar nem frear, sem aviso. Em 479 puxões gravados, nenhum frame se perdeu.
- [ ] **Direção recusada com a mão leve no volante.** Se a EPS para de obedecer com torque entre 80 e 130, o openpilot fica engatado sem esterçar e sem avisar, porque trata a mão como motorista no comando (`interface.py`, `mk4_rearm.py`). Opção: avisar depois de 5 s, mesmo com a mão. Decidir, porque cria um aviso novo para quem dirige segurando o volante.
- [ ] **Aviso de que o motorista assumiu.** Depois de assumir numa curva, nada na tela diz que o openpilot só volta a esterçar com o volante a menos de 30°.
- [ ] **Parada longa e freio de estacionamento.** O openpilot repõe o `SPEED_REAL` que a câmera zera quando desiste de segurar o carro. Se o carro usa esse zero para puxar o freio de estacionamento, ele deixa de puxar. Ver no PHEV35 antes de mudar.
- [ ] **Segunda velocidade no panda.** Tesla e Rivian comparam duas fontes e cortam com mais de 2 m/s de diferença. No PHEV19 o 0x103 serviria ([números](logs-breno-phev19.md#o-que-o-panda-passou-a-conferir)). Falta ver num log do PHEV35 se ele existe e se bate com as rodas: exigido sem isso, pode impedir o engate.
- [ ] **Modo Flex.** Pronto no código e testado só em replay. Falta testar no carro, com o ACC do openpilot e com o original ([roteiro](../docs/VALIDACAO_PHEV35.md)).

O fork segue o [checklist de port da comma](https://github.com/commaai/opendbc/blob/master/docs/CAR_PORTING_CHECKLIST.md), mesmo sem PR.

Dica do Sato para depurar os testes de safety e o CAN packer: `pdb` attach. Atenção a overflow no packer, como passthrough de 64 bits e contadores que viram em 15.
