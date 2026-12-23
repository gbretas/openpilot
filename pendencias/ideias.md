# Pendências do port: Haval H6 PHEV35

Ideias futuras ficam no [ROADMAP](../ROADMAP.md).

## Precisa do PHEV35

- [ ] **Validar no carro** seguindo [VALIDACAO_PHEV35.md](../docs/VALIDACAO_PHEV35.md).
- [ ] **Medir o que está pendente** na [tabela PHEV19 × PHEV35](../docs/HAVAL_H6_NOTES.md#phev19-onde-o-port-foi-feito--phev35-o-carro-do-gustavo).
- [ ] **Fingerprint do PHEV35.** O `launch_env.sh` não força mais a plataforma. Se o carro não for reconhecido, acrescentar o fingerprint tirado das rotas dele, com várias partidas a frio. Ver também se ele responde à consulta de firmware: o carro do Marco não respondeu, e nos logs do Breno a consulta nunca foi feita.
- [ ] **Rota de teste.** O MK4 não tem rota pública em `opendbc/car/tests/routes.py`. Subir uma do PHEV35 e fazer o `test_models.py` passar nela.

## Precisa de logs do MK4

Os do Breno já responderam CRC, contadores, frequências, escalas e a recusa da EPS: [resumo](logs-breno-phev19.md). Falta:

- [ ] **AEB.** Nenhum acionamento gravado. Descobrir por qual mensagem ele freia, porque com o ACC do openpilot habilitado o 0x143 da câmera não passa.
- [ ] **CRC depois de atualização.** Repetir a conferência em todo carro novo: um CRC diferente impede o engate.
- [ ] **Sinais sem uso no port.** Auto hold e freio de estacionamento.

Rotas para estudo:

- MK3, públicas: `756ee253ae4159bc/0000000f--e351b12a40`, `756ee253ae4159bc/0000000d--7104b6ebf0`, `075b133b6181e058/00000163--443c7a62d5`.
- MK4: os rlogs do Breno (fora do repositório). Pedir também ao Marco.

## Código

- [ ] **Parada e arrancada.** Já seguem o ACC original e a `gwm-v1.0` do nGoline nos logs. Falta validar no carro: parada, espera, saída e subida.
- [ ] **Direção abaixo de 30 km/h.** Testar um passo maior que 0,6° por quadro (`MK4_ANGLE_RATE_LOW`).
- [ ] **Gás por velocidade.** O mapa é linear e o carro responde menos em alta. Medir no PHEV35 antes de ajustar.
- [ ] **Modo Flex.** Faltam ler os gestos no carstate, o param `GwmEngageMode`, a flag do panda no `card.py`, o teste com o ACC original e, com a aprovação do Gustavo, o seletor na tela.

O fork segue o [checklist de port da comma](https://github.com/commaai/opendbc/blob/master/docs/CAR_PORTING_CHECKLIST.md), mesmo sem PR.

Dica do Sato para depurar os testes de safety e o CAN packer: `pdb` attach. Atenção a overflow no packer, como passthrough de 64 bits e contadores que viram em 15.
