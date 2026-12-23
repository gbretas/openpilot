# Pendências e ideias — Haval H6 PHEV35 (`h6-mk4`)

- [ ] **Sensores.** Segundo o Sato e fontes públicas, o H6 não tem radar frontal nem lidar. Fontes: H6 3ª geração com 1 câmera frontal Mobileye, 4 câmeras 360, 2 radares de canto traseiros e 12 ultrassônicos; ficha SelfDrive Brasil do PHEV35 2027 com radar frontal não confirmado e LiDAR ausente. O ACC é só câmera, então fica `radarUnavailable=True`. A confirmar no CAN do PHEV35 quando o hardware chegar: sensores de estacionamento, ponto cego (`RADAR_BEHIND`/BSM) e se há lidar.
- [ ] **Fingerprint e rotas do PHEV35.** O PHEV35 nunca rodou este código. Capturar fingerprint CAN, firmware e rotas (passo a passo em `docs/HAVAL_H6_NOTES.md`) e confirmar massa, resposta da direção, aceleração, freio e regeneração. Resolver o FW query pela OBD que volta vazio, em vez de forçar `FINGERPRINT` no `launch_env.sh`.
- [ ] **Validar no carro** seguindo as etapas de `docs/VALIDACAO_PHEV35.md`, incluindo freio e toque para cima cortando tudo nos dois modos de engate.
- [ ] **Parada e arrancada.** Comparar com o `ngoline/gwm-v1.0`.
- [ ] **EPS.** Rever as recusas do EPS depois do contador próprio do STEER_CMD.
- [ ] **Rotas para estudo.**
  - MK3, públicas: `756ee253ae4159bc/0000000f--e351b12a40`, `756ee253ae4159bc/0000000d--7104b6ebf0`, `075b133b6181e058/00000163--443c7a62d5`.
  - MK4: os rlogs do Breno (a chegar) são de um PHEV19 2026/27: servem para conferir sinais, CRC e contadores do MK4, não para o PHEV35. Pedir também ao Marco.
- [ ] **Depuração.** Usar `pdb` attach nos testes de safety e do CAN packer (dica do Sato). Atenção a overflow nos sinais do packer, como passthrough de 64 bits e counters que viram em 15.
- [ ] **Modo Flex.** A safety do panda está pronta (com testes). Faltam a fiação dos gestos no carstate, o param `GwmEngageMode`, o `safetyParam` no `card.py`, a lógica dos três estados no selfdrived/controlsd e a indicação na tela.
- [ ] **CRC e contador do 0xC7, 0x120 e 0xB5.** Hoje são ignorados no panda e no parser: no 0xC7 o algoritmo é desconhecido, no 0x120 o xor do bloco A não é constante no MK4, e o 0xB5 nunca foi conferido. Confirmar com rlogs do PHEV35, incluindo a virada do contador (0-14), e ligar a validação.

## Padrão de qualidade (checklist da comma)

Regra do fork: seguir o [CAR_PORTING_CHECKLIST](https://github.com/commaai/opendbc/blob/master/docs/CAR_PORTING_CHECKLIST.md), mesmo sem PR upstream. Já atendido no `gwm.h`: 100% de cobertura de linha e de ramo, MISRA e mutação (117/117), ruff e ty limpos. Falta:

- [ ] **Identificação automática.** O carro deve ser identificado em partidas a frio repetidas, sem `FINGERPRINT` forçado nem cache. Hoje o `launch_env.sh` força a plataforma e pula o FW query.
- [ ] **FW query.** Endereços e barramentos certos, sem gerar DTC no painel. Variantes que precisam de controle diferente (PHEV19 × PHEV35) devem ser distinguidas. FW desconhecido não pode cair numa plataforma incompatível.
- [ ] **Sinais conferidos com rlogs do PHEV35.** Endereços, tamanhos, frequências, escalas e sinais de pedais, marcha (incluindo valores desconhecidos), regeneração, freio de estacionamento, auto hold, portas, cinto, piscas e BSM.
- [ ] **Mensagens inválidas.** Mensagem ausente, velha ou com CRC errado deve deixar o CAN inválido. Mensagens de frequência variável precisam de frequência explícita no parser.
- [ ] **Parâmetros do veículo.** Fonte confiável para entre-eixos, steerRatio e massa. `minSteerSpeed`, `minEnableSpeed`, `autoResumeSng` e `steerAtStandstill` iguais ao comportamento observado.
- [ ] **Rota de teste.** O MK4 não tem rota pública em `opendbc/car/tests/routes.py`. Subir uma rota do PHEV35 e fazer o `test_models.py` passar nela (CAN válido, safety concordando com o carstate e aceitando os comandos).
- [ ] **`test.sh` completo** do opendbc (lint, codespell, cpplint, todos os testes) e build do openpilot (`scons`) num ambiente com todos os submódulos.

## Futuro

- [ ] Avaliar levar o port para o sunnypilot ou propor upstream na comma.
- [ ] **Futuro: Experimental Mode** (parar em sinal vermelho/placa de pare). Exige longitudinal do openpilot estável no H6; validar no PHEV35.
- [ ] **Futuro: reduzir em lombadas** usando dados de mapa (OSM `traffic_calming=bump/hump`). Recurso próprio do fork; avaliar o que o sunnypilot e outros forks já têm.
