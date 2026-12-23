# Haval H6 MK4 — notas da branch `h6-mk4`

Base: commaai/openpilot master + o port do Marco (`elmarculino/*@mk4-v1`). O submódulo `opendbc_repo` aponta para `gbretas/opendbc@h6-mk4`. Créditos em [HAVAL_H6_CREDITS.md](HAVAL_H6_CREDITS.md), pendências em [../pendencias/ideias.md](../pendencias/ideias.md) e roteiro de testes no carro em [VALIDACAO_PHEV35.md](VALIDACAO_PHEV35.md).

## PHEV19 (onde o port foi feito) × PHEV35 (o carro do Gustavo)

Os valores no código vieram do PHEV19 2026/27 (carros do Marco, do Breno e do nGoline). Nenhum foi medido no PHEV35: firmware, fingerprint, massa e resposta da direção e do longitudinal precisam ser confirmados com rotas do Gustavo.

| Item | Valor atual (PHEV19) | PHEV35 |
|---|---|---|
| Fingerprint de FW | `0x7e0`: `3612100XEB83000 / S013A01XKN34003` (`opendbc/car/gwm/fingerprints.py`) | pendente |
| Fingerprint CAN | dicionário de 73 IDs (`fingerprints.py`, dongle do Marco) | pendente; comparar IDs e tamanhos |
| Forçar plataforma | `launch_env.sh` exporta `FINGERPRINT=GWM_HAVAL_H6_MK4` e `SKIP_FW_QUERY=1` | tirar quando o FW query responder. Sem 0xB5 e 0xC7 no barramento, que só o MK4 tem, o port entra em dashcam |
| CAN IDs de controle | 0xA1, 0xB5, 0xC7, 0x120, 0x12B, 0x13B, 0x143, 0x147, 0x254, 0x2AB, 0x23D | pendente; confirmar no cabana |
| Massa | `CarSpecs` sem `mass` explícito | pendente |
| Entre-eixos / steerRatio | 2,738 m / 18,0; repetidos no `gwm.h` (`GWM_ANGLE_STEERING_PARAMS`) | pendente; os dois lugares precisam bater |
| Limite de ângulo | 360° no panda e no `CarControllerParams` | pendente |
| Resposta longitudinal | gás, freio e regeneração ajustados no PHEV19 | pendente |

## Como capturar do PHEV35

Scripts do próprio openpilot, rodados por SSH no comma (`/data/openpilot`):

1. **FW (ao vivo).** Com o carro ligado: `python3 tools/scripts/car/fw_versions.py --debug --brand gwm`. Guarde a saída inteira, mesmo se vier vazia.
2. **CAN (ao vivo).** Com o openpilot parado e o `pandad` rodando, em modo original do carro: `python3 tools/scripts/get_fingerprint.py`. Deixe rodar por pelo menos 30 s.
3. **CAN (de uma rota).** Alternativa: `python3 tools/scripts/fingerprint_from_route.py "<dongle>/<rota>"`.
4. **Rotas.** Grave 20-30 min com o openpilot desligado:
   - partida e parada em semáforo;
   - curvas fechadas devagar;
   - estrada a 60-100 km/h;
   - cada gesto da alavanca, botão do volante, freio e acelerador isolado, com alguns segundos entre eles.
5. **Compartilhar.** No comma connect, preserve a rota, libere os rlogs e mande o ID `dongle/rota`.
6. **Análise.** Use `tools/cabana` contra o DBC `gwm_haval_h6_mk4` e `tools/plotjuggler` para ângulo, velocidade e pedais. Para rodar o fingerprint de FW de novo sobre rotas, use `tools/scripts/test_fw_query_on_routes.py`.

## Ligar e desligar

**Desligar é igual em todos os modos, como no padrão da comma:** freio ou qualquer toque para cima na alavanca desliga direção e ACC. No mesmo frame do freio o panda zera `controls_allowed` e recusa qualquer comando de direção, gás ou freio. Soltar o freio não religa nada, e nenhum gesto liga com o freio pressionado.

Os modos de engate (param `GwmEngageMode`) só mudam como se **liga**:

- **Padrão** é o único ligado no código hoje. O puxão até o fim do curso liga direção + ACC.
- **Flex** está em implementação. O toque leve liga só a direção e o puxão até o fim liga o ACC. A safety do panda (`GwmSafetyFlags.FLEX_ENGAGE`) e os testes já estão no opendbc; faltam a fiação no carstate, o param e a tela.
