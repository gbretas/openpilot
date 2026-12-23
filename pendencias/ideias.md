# Pendências do port: Haval H6 PHEV35

Ideias futuras ficam no [ROADMAP](../ROADMAP.md).

## Precisa do PHEV35

- [ ] **Validar no carro** seguindo [VALIDACAO_PHEV35.md](../docs/VALIDACAO_PHEV35.md).
- [ ] **Medir o que está pendente** na [tabela PHEV19 × PHEV35](../docs/HAVAL_H6_NOTES.md#phev19-onde-o-port-foi-feito--phev35-o-carro-do-gustavo).
- [ ] **Identificação automática.** Descobrir por que a consulta de firmware volta vazia (endereços, barramentos, sem gerar erro no painel) e tirar a plataforma forçada do `launch_env.sh`. O carro deve ser reconhecido em partidas a frio repetidas, e um firmware desconhecido não pode cair numa plataforma incompatível.
- [ ] **Rota de teste.** O MK4 não tem rota pública em `opendbc/car/tests/routes.py`. Subir uma do PHEV35 e fazer o `test_models.py` passar nela.

## Precisa de logs do MK4

- [ ] **CRC e contador de 0x120, 0xB5 e 0xC7** (em andamento, com os logs do Breno). No 0xC7 o algoritmo é desconhecido, no 0x120 a constante do CRC muda de um frame para outro e o 0xB5 nunca foi conferido. Incluir a virada do contador (0-14) e ligar a conferência no panda e no parser.
- [ ] **Sinais.** Conferir escalas, frequências e valores desconhecidos de pedais, marcha, regeneração, auto hold, portas, cinto, piscas e ponto cego.
- [ ] **Mensagens inválidas.** Mensagem ausente, velha ou com CRC errado deve deixar o CAN inválido.
- [ ] **EPS.** Rever as recusas do EPS depois do contador próprio do `STEER_CMD`.

Rotas para estudo:

- MK3, públicas: `756ee253ae4159bc/0000000f--e351b12a40`, `756ee253ae4159bc/0000000d--7104b6ebf0`, `075b133b6181e058/00000163--443c7a62d5`.
- MK4: os rlogs do Breno (a chegar). Pedir também ao Marco.

## Código

- [ ] **Parada e arrancada.** Comparar com a `gwm-v1.0` do nGoline.
- [ ] **Modo Flex.** Faltam ler os gestos no carstate, o param `GwmEngageMode`, a flag do panda no `card.py`, o teste com o ACC original e, com a aprovação do Gustavo, o seletor na tela.
- [ ] **Verificações depois das últimas mudanças.** A última rodada registrada no histórico do `gwm.h` (cobertura de 100%, MISRA e mutação) é do commit `cb594195` do opendbc, e o arquivo mudou depois. Rodar o `test.sh` completo do opendbc e o build do openpilot.

O fork segue o [checklist de port da comma](https://github.com/commaai/opendbc/blob/master/docs/CAR_PORTING_CHECKLIST.md), mesmo sem PR.

Dica do Sato para depurar os testes de safety e o CAN packer: `pdb` attach. Atenção a overflow no packer, como passthrough de 64 bits e contadores que viram em 15.
