# Pendências e ideias — Haval H6 PHEV35 (`h6-mk4`)

- [ ] **Sensores.** Segundo o Sato e fontes públicas, o H6 não tem radar frontal nem lidar. Fontes: H6 3ª geração com 1 câmera frontal Mobileye, 4 câmeras 360, 2 radares de canto traseiros e 12 ultrassônicos; ficha SelfDrive Brasil do PHEV35 2027 com radar frontal não confirmado e LiDAR ausente. O ACC é só câmera, então fica `radarUnavailable=True`. A confirmar no CAN do PHEV35 quando o hardware chegar: sensores de estacionamento, ponto cego (`RADAR_BEHIND`/BSM) e se há lidar.
- [ ] **Fingerprint e rotas do PHEV35.** Capturar o fingerprint CAN e rotas (passo a passo em `docs/HAVAL_H6_NOTES.md`). Aceleração, freio e regeneração podem diferir do PHEV19. Resolver o FW query pela OBD que volta vazio, em vez de forçar `FINGERPRINT` no `launch_env.sh`.
- [ ] **Validar na estrada** os modos Padrão e Flex e a safety do panda nos dois.
- [ ] **Parada e arrancada.** Comparar com o `ngoline/gwm-v1.0`.
- [ ] **EPS.** Rever as recusas do EPS depois do contador próprio do STEER_CMD.
- [ ] **Rotas para estudo.**
  - MK3, públicas: `756ee253ae4159bc/0000000f--e351b12a40`, `756ee253ae4159bc/0000000d--7104b6ebf0`, `075b133b6181e058/00000163--443c7a62d5`.
  - MK4: pedir ao Breno e ao Marco que compartilhem rotas no comma connect com rlogs.
- [ ] **Depuração.** Usar `pdb` attach nos testes de safety e do CAN packer (dica do Sato). Atenção a overflow nos sinais do packer, como passthrough de 64 bits e counters que viram em 15.
- [ ] **Futuro.** Avaliar levar o port para o sunnypilot ou propor upstream na comma.
- [ ] **Futuro: Experimental Mode** (parar em sinal vermelho/placa de pare). Exige longitudinal do openpilot estável no H6; validar no PHEV35.
- [ ] **Futuro: reduzir em lombadas** usando dados de mapa (OSM `traffic_calming=bump/hump`). Recurso próprio do fork; avaliar o que o sunnypilot e outros forks já têm.
